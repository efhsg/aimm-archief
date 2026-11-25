# Bouwverslag R1 — Rekenregels uit de skill

Rekenversie 4 bewaart de persoonlijke normtoetsen, de gewogen houdprijs en modelzone,
de rapportmaatstaven, historische afleidingen, uitkeringen en alternatieven. Beheer
schrijft het ene persoonlijke profiel met migratie 0028. Het opgeslagen profiel wordt bij
nieuwe runs opgelost en maakt via de opgeloste normen deel uit van de runidentiteit.

Gebouwd vanuit `ffdd5687700f4cc5264d69946a3a36f441069234`. Het bevroren
[specbestand](../spec.md) was 9.899 bytes en had SHA-256
`fd1fb9f7e30f7686d7e2dc3037969d9775e532edbcfd2d1cd75e42a0d1de52c8`.
`sha256sum --quiet -c SHA256SUMS` slaagde in de aangeleverde export `aandeel` 3.57.2.

## Resultaten en bewijs

| Resultaat | Uitvoering en waargenomen bewijs |
|---|---|
| 1 · Run-uitvoer | `Runs.maak` en `bereken_run` bewaren de bestaande jaarpaden en gewogen kasstromen naast `grensafstanden`, `uitkeringsrendement`, `historie`, `waardering`, `positielimiet` en `modelverdeling`. Analyse leest de bewaarde historische kruistoets. De vergelijking met de v3-referentie gaf één verschil op gedeelde paden, `calculation_version`. Beleid, scenariopaden, gewogen kasstromen, statussen en de expliciete positielimiet van 0,05 sloten aan. |
| 2 · Houdgrens en zone | `decision.beslis` past A.10 en A.13 toe op `gewogen.irr`. `q_toets` stuurt in v4 zowel Analyse als de toelating van KOPEN. `test_gewogen_normen`, `test_statusvoorrang` en `test_v4_advies_volgt_opgeslagen_q_toets` toetsen beide grenzen, 0, `null`, kredietlacune en conditionele of ontbrekende IRR. Bij H = 1 gaf €109,99999995 KOPEN en werd het advies toegelaten, ook bij gelijke normen en K(q) < €100. Bij €109,99999980 gaf de run HOUDEN en werd KOPEN geweigerd. |
| 3 · Beslisprofiel | `test_beslisprofiel_http` las de migratiewaarden 10%, 5%, 4% en 10% via GET. Een geldige PUT met q 8% en `houdgrens: null` bleef na GET staan. 401, 403, 415 en beide 422-gevallen behielden het profiel. `test_profielwijziging_en_variant` controleert herkomst `beslisprofiel` bij weglating van eerder expliciete q, verplichte reden bij expliciete wijziging, afwijzing bij een ongeldige opgeloste houdgrens en run-ID bij herhaling. Op de gedaalde variantkasstromen gaf het oude profiel HOUDEN en het nieuwe KOPEN. De ouder bleef bytegelijk. `test_snapshotkeuze_en_ontbrekende_verwijzingen` herhaalde de doelrun met afwijkende latere snapshothistorie en gewijzigd profiel. De opgeslagen alternatieven en normen leidden tot nul verschillen. |
| 4 · Alternatieven | `decision.alternatieven` bewaart maatstaf, valuta, bron, peildatum en de grondslag vóór kosten en belastingen. De vergelijkingsproef op de skillfixture gaf bij H = 3 precies 38 overlappende USD-vensters over 1985–2024. De EUR-vergelijking had status ‘context’ met reden. Min/max, gemiddelde, p10/p90 en verliesfrequentie sloten aan. `test_historie_met_nul_en_totaalverlies` controleert nul, −100%, korte reeks, afgesloten jaren, bron en toepasselijkheid van percentielen. De proef controleerde 3%, nul en −1% geldige rente en onbruikbare bron, peildatum, looptijd en valuta. |
| 5 · Weergave | V4-`toon` en Analyse tonen houdgrens, K(houdgrens) en modelzone met waarde of status. `test_analyses_per_effect` controleert drie v3-versiemeldingen, behoud van de runs, de exacte q-grens en nul webverbindingen. `test_advies_en_beslissing_per_run` gebruikt dezelfde exacte v3-grens voor advies. De v3-`toon`-proef vergeleek 6.598 bytes met de formatter en leesprojectie uit de broncommit. Beide hadden SHA-256 `f57e7e80af1f45724f8f0b7cbea481c7ab69431f1338a94b0c8c065f42417729`. V3-`herhaal` gaf de versieweigering. |
| 6 · Bijlage A | [Bijlage A](../../../../../project/aimm_mvp.md#a10-persoonlijke-koopgrens-en-beslislogica) en de [statustabel](../../../../../project/aimm_mvp.md#statustabel) gebruiken dezelfde gewogen regel (K(r) = Σ_s w_s K_s(r)) voor q en houdgrens. A.13 vermeldt per regel de skillfunctie, toepassingsgrens en tolerantie. A.14 noemt de opgeloste normen en modelzone. De formulecontrole en de grensproeven gebruiken geen afgeronde getallen. |

## Koppeling met de skill

De Ahold-proef gebruikte de expliciete ontvangsten en verkoop per scenario die
`model_result._scenario` op `examples/Ahold/model-vastgesteld.json` berekent.
De vergelijkingsinvoer gebruikte de AIMM-jaarbrug met deze ontvangsten en verkoop als
expliciete aannames. De in de proef gebruikte openingsbalans was synthetisch.

| AIMM-veld of pad | Skillpad voor invoer en uitvoer | Normaal geval en faalgeval |
|---|---|---|
| `gewogen.irr`, `gewogen.koopgrens`, `houdprijs` en `grensafstanden` | `model.scenarios[].components`, `weighted_results.aggregate_cashflows`, `model_result.return_at` en `required_return_price` → `cover.price`, `cover.price_decision.buy_limit`, `cover.hold_price`, `cover_layout._zones` | Ahold €32,75, K(q) 35,8496755933039085 en K(houdgrens) 38,8998229586951663. Afstanden 0,09464658300164606 en 0,18778085370061576. De kredietlacune onderdrukt de bruikbare houdprijs en blokkeert de q-toets met dezelfde reden. |
| `q_toets`, `modelzone`, `gevoeligheden[].irr` en `modelzone` per gevoeligheid | `model.variant_groups[].scenario_refs` → `variant_groups[].weighted_return`, `model_result.meets_return`, `belief_results.return_zone` en `cover.decision_sensitivity.display` | Centraal KOPEN met 0,11427617358274257. Zwakkere dollar KOPEN met 0,09803893959978841. Hogere Ke VERKOPEN met 0,04252451290328736. Een conditionele IRR en een ontbrekende IRR krijgen een reden zonder zonelabel. |
| `uitkeringsrendement` | `cover_evidence.validate` → `cover.evidence_data.returns`, `cover_layout._price`, `sources7` | Gerealiseerd dividend FY2025 bron 2 en aangekondigde inkoop 2026 bron 12. Totaal 0,07324133374806480346, weergegeven als 7,3%. Nulinkoop geeft alleen het dividendrendement. Ontbrekende grondslag bij elk van beide componenten, nulbeurswaarde, negatieve uitkering en valutamismatch geven een reden bij het totaal en behouden de bruikbare component. |
| `historie`, `waardering` | `price_quality_data.chart`, `company_data.prepare_growth`, `confidence_view.prepare_page_view`, `model_display.nominal_outcome` → `business_page.price_quality_data`, waarderingsprojectie en `company_page` | Jaarsnapshot levert K/W en EV/EBITDA met hun bronkoers, en afleidingen uit aanwezige jaarposten. `test_snapshotkeuze_en_ontbrekende_verwijzingen` controleert de aansluiting op de doelrun. `test_analytics` toetst onbruikbare multiples en hun reden, waaronder niet-positieve EBITDA. Gewogen V0 en vereiste verkoop gebruiken de bestaande waarderingspaden en de gewogen dividenden. Een ontbrekende maatstaf of blokkade geeft de bijbehorende status en reden. |
| `alternatieven` | `model.decision_checks.alternatives[]`, `decision_evidence.alternatives` en `historical_distribution` → `audit_page.prepared.rows`, `model-resultaat.json:decision_checks.alternatives[]` | Ahold CAPM 0,0776, EUR, 2026-11-02, bronnen 13 en 14. De fixture voor p. 5 bewaart bron, peildatum en 38 USD-vensters. Onbruikbare p. 5-invoer blijft zichtbaar met de veldreden. |
| `modelverlieskans`, `modelverdeling` | `scenarios[].horizon_irr`, `weighted.weights_normalized` → `audit_common.stock_distribution` | Ahold 0,10 en de fictieve p. 5-fixture 0. Een ontbrekende IRR bij een positief gewogen scenario krijgt ‘niet van toepassing’ met reden. |

### Aannamebestand

De bestaande omhulling `{"waarde": ..., "reden": "..."}` dient voor expliciete variantwijzigingen.
Met `houdgrens: null` valt de houdtoets uit. Drie optionele velden leveren aanvullende
analistinvoer:

- `uitkeringen` bevat `dividend` en `inkoop` met `bedrag`, `periode`, `bron`, `grondslag`,
  `valuta` en `peildatum`, plus `beurswaarde` met `bedrag` en `valuta`. Bruto inkoop
  en beurswaarde gebruiken dezelfde eenheid. De koersvaluta komt uit de koersherkomst.
- `alternatieven` bevat `beleggersvaluta` en `rijen` met de bronvelden uit
  `decision_evidence.alternatives`. Een historische rij geeft ook `distribution`
  met `kind: historical_annual`, `return_basis: total_return`, `period`, `values`
  en `source_refs`.
- `gevoeligheden` bevat omhulde rijen met een `naam` en `wijzigingen`. De wijzigingen
  vervangen de vermelde velden van de opgeloste rekeninvoer. Een gewijzigd veld `scenarios`
  levert de vier volledige scenario’s. Per rij rekent AIMM de kasstromen en blokkades door.

## Bestanden en controles

- Rekenwerk, contract en opslag staan in `backend/src/aimm/analytics/` en migratie
  `0028_beslisprofiel.py`. De Application-laag voedt de run uit Evidence, stelt het
  profiel via GET en PUT beschikbaar en toont de opgeslagen leesprojecties.
- Het Beheer-formulier, Analyse, de gedeelde API-client en de gegenereerde OpenAPI-typen
  staan onder `frontend/src/`. `scripts/verify-ahold-keten-live.sh` maakt bij
  `--acceptatie` een extra run met het standaardprofiel en leest de drie velden via HTTP.
- De gerichte pytest-proeven staan in `test_rekenregels_v4.py`, `test_analytics.py` en
  `test_runopslag_integration.py`. De testdatabase herstelt het singletonprofiel met de
  migratiedefaults tussen proeven.

| Opdracht | Uitkomst en log in `artifacts/r1/` |
|---|---|
| `uv run --locked pytest -q tests/test_analytics.py tests/test_rekenregels_v4.py tests/test_http.py tests/test_auth.py` | 112 geslaagd. Ruff, formatter, mypy en 13 importcontracten geslaagd. `backend-controles.log` |
| `AIMM_DB_TEST_AS_APP=1 docker compose run --build --rm -T test pytest -q tests/test_runopslag_integration.py` | 22 geslaagd. Acht waarschuwingen uit het bestaande gebruik van SQLAlchemy `Result.tuples()`. `pytest-postgres.log` |
| `uv run --locked python ../artifacts/r1/toets_handoff.py ../artifacts/r1` vanuit `backend/` | Ahold, p. 5 en v3/v4 binnen A.13. `skillvergelijking.log` |
| `uv run --locked python ../artifacts/r1/toets_v3_toon.py` vanuit `backend/` | Bytegelijke v3-uitvoer. `v3-toon.log` |
| `pnpm exec tsc --noEmit`, `pnpm exec eslint .`, `sh scripts/api-types.sh --check` | Geslaagd. `frontend-controles.log` en `api-types.log` |
| Chromium op de worktreestack | Geldige PUT en teruglezing na herladen op 375 en 1280 px. `beheer-browser.log` |
| `sh scripts/verify-invoerbehoud.sh` | De wrapper weigerde de ongecommitte werkboom. Dezelfde Chromium-proef `scripts/invoerbehoud.mjs` draaide tegen de worktree-webimage en gaf drie geslaagde gevallen. `verify-invoerbehoud.log` en `invoerbehoud-browser.log` |
| `sh -n scripts/verify-ahold-keten-live.sh` en `git diff --check` | Geslaagd. `werkboom-controles.log` |

De integrale opdracht `sh scripts/check.sh` heeft in deze bouwstap geen eigen exitstatus.
De live Ahold-proef met leverancier en documentlezing is in deze bouwstap niet uitgevoerd.

## Herstel van R1-F1, R1-F2, R1-F4 en R1-F5

| Bevinding | Wijziging en gericht bewijs |
|---|---|
| R1-F1 · Resultaat 1 | `waardering.curve` bewaart domein, ankers en per multiple de schaalfactor en de IRR als waarde of status met reden. Zoals in `belief_results.derive_curve` schaalt alleen de operationele verkoopwaarde per scenario. Netto kas en claims blijven vast, evenals gewogen dividenden en scenariogewichten. AIMM gebruikt zijn eigen `horizonrendement`. De vergelijking van `model-vastgesteld.json` via het AIMM-aannamebestand met `rapport7.json → confidence_page.valuation_view.curve` gaf exact 29 punten in het domein 12×–18×. Alle multiples, factoren, ankers en IRR’s sluiten binnen A.13 aan. Bij 12× bewaart AIMM 0,023155286045140271102512497091449 tegenover 0,023155286045140264 in de skill. De proef gebruikt dezelfde gedateerde Ahold-ontvangsten en expliciete verkopen met een synthetische AIMM-openingsbalans en eindfasekalibratie voor het fundamentele anker. `test_waarderingscurve_bewaart_irr_of_reden_per_punt` toont een negatieve, maar berekenbare IRR en een onberekenbaar punt bij negatieve geschaalde verkoop. Ontbrekende brug geeft status en reden voor de curve. `test_snapshotkeuze_en_ontbrekende_verwijzingen` leest curvepunten terug uit PostgreSQL en herhaalt de run met nul verschillen. |
| R1-F2 · Resultaat 4 | `bereken_run` gebruikt de opgeloste P0-datum voor alternatieven. `test_alternatieven_volgen_koersdatum_en_aantoonbare_looptijd` accepteert rente van 2 november en weigert 3 november bij P0 op 2 november en snapshot op 4 november. De PostgreSQL-proef weigert de rente van 3 november ook bij een gerefereerde koers met handelsdatum 2 november en een snapshot van 3 november. Ahold CAPM op 2 november blijft 0,0776 met bronnen 13 en 14. |
| R1-F4 · Resultaat 1 | `uitkeringsrendement` bewaart de aangeleverde componentgegevens naast de uitkomst. `test_uitkeringsrendement` controleert dat dividend −1 periode FY2025, bron 2 en grondslag ‘gerealiseerd’ behoudt. Het totaal erft de onbruikbaarheidsstatus en reden, en de inkoop blijft bruikbaar. De Ahold-vergelijking geeft bij geldige invoer totaal 0,07324133374806480345572374437909364 binnen A.13. |
| R1-F5 · Resultaat 4 | De rente moet worden aangehouden tot een opgegeven vervaldatum die overeenkomt met P0 plus H. `test_alternatieven_volgen_koersdatum_en_aantoonbare_looptijd` accepteert 3% met die vervaldatum. Ontbrekende en afwijkende vervaldatum en verkoop vóór afloop, ook zonder vervaldatum, krijgen ‘niet van toepassing’ met de looptijdreden. De p. 5-proef bevestigt verder 3%, nul en −1% voor het EUR-voorbeeld en weigert verkeerde valuta en looptijd. |

`waarderingsbasis` in het bestaande aannamebestand legt de vergelijkbare verkoopmaatstaf
per aandeel op H vast als `maatstaf_op_h` en de vaste netto kas of claims per aandeel in
`netto_brug_op_h` per scenariorol. Een brug van nul wordt expliciet opgegeven. Met een
vergelijkbare `maatstaf_nu` en `netto_brug_nu` krijgt de curve een huidig anker. Een
`historische_band` met `laag` en `hoog` op dezelfde maatstaf kan het domein verlengen.
De Ahold-proef vertaalt hiervoor de bestaande `forward_multiple` uit de bevroren
skillinvoer. Bij ontbrekende grondslag krijgt de curve een status met reden.

De serveruitvoer bij exit 1 (191 geslaagd) wijst op migratie 0028 als oorzaak van de
falende tabeldekking in de dossierverwijderproef. `analytics.beslisprofiel` hoort bij
alle analyses en heeft geen dossiersleutel. De proef vereist nog steeds classificatie
van elke aangetroffen tabel en controleert dat de enige profielrij exact gelijk blijft
na verwijdering. Het afzonderlijke `#loop-log-2957-1` was niet beschikbaar in de
gebonden werkboom. De analyse gebruikt het door de server aangeleverde fragment en
de gerichte heruitvoering. De recente PostgreSQL-proef had twee bestaande
SQLAlchemy-waarschuwingen over `Result.tuples()`.

| Controle | Uitkomst en log onder `artifacts/r1/` |
|---|---|
| `cd backend && uv run --locked pytest -o addopts= -q tests/test_rekenregels_v4.py tests/test_analytics.py` | Exit 0, 104 geslaagd. `herstel-pytest-kern.log` |
| `cd backend && uv run --locked python ../artifacts/r1/toets_handoff.py ../artifacts/r1` | Exit 0, Ahold-curve, p. 5 en gedeelde v3/v4-paden binnen A.13. `herstel-skillvergelijking.log` |
| `docker compose run --build --rm -T test pytest -o addopts= -q -m integration tests/test_security_delete_integration.py tests/test_runopslag_integration.py::test_snapshotkeuze_en_ontbrekende_verwijzingen --tb=short` | Exit 0, 7 geslaagd. `herstel-postgres.log` |
| `uv run --locked ruff format --check` en `ruff check` op zes geraakte Python-bestanden, plus `uv run --locked mypy` en `uv run --locked lint-imports` vanuit `backend/` | Exit 0. 147 getypeerde bronbestanden en 13 importcontracten. `herstel-backend-controles.log` |
| `sh scripts/verify-invoerbehoud.sh` | Exit 1 bij de voorcontrole. De wrapper vereist dat HEAD de te testen wijzigingen bevat. `herstel-verify-invoerbehoud.log` |

De volledige integratiesuite en `sh scripts/check.sh` wachten op de servercontrole.
De live Ahold-acceptatie heeft geen uitvoeringsbewijs voor dit herstel.

## Herstel van R2-F2

De regel **Waarderingscurve** in [A.13](../../../../../project/aimm_mvp.md#a13-op-te-slaan-uitvoer-en-aansluitcontroles)
legt voor Resultaat 6 de status ‘Geldig · alleen skill’, `belief_results.derive_curve`
en het inclusieve bereik van de schaalfactor 0,05 tot 10 vast. De factor schaalt per
scenario de operationele verkoopwaarde per aandeel op H. A.13 geldt voor de ongeronde
getallen en vereist exacte aansluiting voor aantallen en statussen.

De [bestaande Ahold-vergelijking bij R1-F1](#herstel-van-r1-f1-r1-f2-r1-f4-en-r1-f5)
gaf in `artifacts/r1/herstel-skillvergelijking.log` 29 curvepunten aan beide kanten.
De multiples, factoren, ankers en IRR’s sloten aan binnen de A.13-toleranties.

<!-- promptmanager-loop-run-trace run=201 -->
## Runspoor looprun #201

Dit runspoor vat het opgeslagen bewijs van looprun #201 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 201
- Keten: `Implementation loop`
- Branch: `delivery/run-201-r1-rekenregels-skill` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `48cf9892a9f8`, spec `fd1fb9f7e30f`

### Release

- Releasecommit: `a27fd86a1ad4`
- Mergecommit: `f817f4858f27`
- Gedeployde commit: `f817f4858f27`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `48cf9892a9f8`, spec `fd1fb9f7e30f`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `48cf9892a9f8`, spec `fd1fb9f7e30f`
- Eerdere controlerondes: 2

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 5, gecontroleerde versie inhoud `0cfb2f12c4cc`, spec `fd1fb9f7e30f`, bevindingen: 5
  - hoog: Resultaat 1 vereist opgeslagen financiële waarden voor alle vijf tekenpaden, maar voor Ahold ontbreken de rendementspunten van 'confidence\_page.valuation\_view.curve' (bij 12× is de IRR 0,023155286045140264) en statusredenen voor die punten, waardoor R2 de waarderingsgrafiek alleen kan vullen door o…
  - hoog: Resultaat 4 begrenst alternatieven op de analysepeildatum, maar met een P0-datum van 2 november en een snapshot van 4 november accepteert de run een rentepeildatum van 3 november doordat hij de snapshotdatum gebruikt.
  - hoog: Bij een geldige handmatige P0 voor een aandeel met één EUR-notering ontbreekt de koersvaluta in de P0-herkomst, waardoor gedocumenteerd EUR-dividend en EUR-nulinkoop als onbruikbaar worden opgeslagen en het totaal uit Resultaat 1 en acceptatiepunt 1 ontbreekt.
  - hoog: Resultaat 1 vereist periode, bron en grondslag per component in de run-uitvoer, maar bij het voorgeschreven faalgeval met dividendbedrag −1 verliest de dividenduitvoer ook de aangeleverde periode FY2025, bron 2 en grondslag ‘gerealiseerd’.
  - hoog: Resultaat 4 vereist voor risicovrije rente een looptijd H, maar de EUR-voorbeeldrente van 3% blijft ‘bruikbaar’ wanneer de vervaldatum ontbreekt en 'holding\_basis' verkoop vóór afloop aangeeft, zolang de ingestelde vergelijkingshorizon gelijk is aan H.
  - Tegelijk met de controles (item #2957): controles red in 197 s, review in 168 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `83bc450f5c55`, spec `fd1fb9f7e30f`, bevindingen: 2
  - hoog: Bij de kredietlacune uit acceptatiepunt 2 bewaart de waarderingscurve met H=1, koers €100, verkoop €111, maatstaf 10 en nulbruggen de q- en houdomslag van 11× en 10,5× als ‘bruikbaar’ zonder reden, waardoor deze normtoetsen de A.10-blokkade uit Resultaat 2 omzeilen.
  - middel: Voor de nieuwe waarderingscurve die bij Ahold 29 IRR-punten opslaat, mist A.13 de vermelding ‘Geldig · alleen skill’, de functie 'belief\_results.derive\_curve' en de toepassingsgrens van schaalfactor 0,05 tot 10 die Resultaat 6 per nieuwe regel vereist.
  - Tegelijk met de controles (item #2964): controles green in 183 s, review in 146 s
- Reviewronde 3: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `48cf9892a9f8`, spec `fd1fb9f7e30f`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #2971): controles green in 178 s, review in 25 s

### Acceptatieproeven

- Versie `a27fd86a1ad4`: ONVOLLEDIG

### Eigenaarsbesluiten

- 2026-11-25 23:25:24: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
