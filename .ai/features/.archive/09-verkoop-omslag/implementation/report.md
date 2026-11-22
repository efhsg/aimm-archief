# Uitvoeringsverslag verkoop op H en omslagpunten

Gebouwd volgens de vastgezette spec met SHA-256 `23cc3d2c6c214aa0a7647ea2cbc1500308db160ea6daed21b9de5fb8191519eb`. Nieuwe runs krijgen rekenversie **3** en contractversie **3.0**.

## Herstel R1-F1 · Resultaat 3

De omslag-kₑ gebruikt de hoogste terminale groei van de scenario’s die meetellen in K(q) als open geldigheidsgrens. De rasterzoektocht slaat kₑ ≤ g over en gebruikt het positieve limietteken bij g om een tekenwissel tot aan het eerste geldige rasterpunt te halveren. De omgekeerde groeitoets doorloopt haar gewone raster.

`test_omslag_k_e_tussen_g_en_eerste_geldige_roosterpunt` reproduceerde de melding ‘geen oplossing in het interval’ vóór het herstel. Op de herstelde code vindt de test **2,2%** in **[1,9%, 2,4%]** bij **g = 2%**. Met H = N = 1, één aandeel per scenario, geen dividend of overtollige cash en terminale FCFE €0,08976 geeft terugvullen bij q = 10% exact **K(q) = €40,80**. De bestaande test bevestigt de melding ‘geen oplossing in het interval’ voor het volledig ongeldige interval [1%, 2%].

| Controle op de herstelde code | Resultaat |
|---|---|
| `cd backend && uv run --locked pytest -q -s tests/test_analytics.py -k 'omslag_k_e or omgekeerde_toets'` | Exit 0, 14 geslaagd, 67 gedeselecteerd. De selectie dekt de omslag-kₑ en de omgekeerde groeitoets. [Kerntestlog](../../../../../artifacts/verkoop-omslag-r1-f1-kerntests.log) · [Reproductie vóór herstel](../../../../../artifacts/verkoop-omslag-r1-f1-voor-herstel.log) |
| `sh scripts/verify-ahold-keten-live.sh` | Exit 0 op `7d4a756bcf0f72563bec413ae9fad5ccbaa1b1ef`. De economische regressie tegen opdracht 8 slaagde. Terugvullen van de gewogen omslagmultiple en van de omslag-kₑ (0,07642570207885421332283717061156416) gaf beide K(q) = €34,58 op de cent. Met gesloten leverancierstoegang bleven de tellingen 7 imports en 7 leveringen en werden 8 runs opgeslagen. Het script ruimde Compose-project `aimm-verify-20261122t220924z-ee4937` op. [Live-log met `toon` en terugrekening](../../../../../artifacts/verify-ahold-keten-live-20261122T220924Z.log) |
| Ruff op `api.py` en `test_analytics.py`, `cd backend && uv run --locked mypy`, `git diff --check` | Exit 0. Ruff bevestigde ook het formaat van beide bestanden. Mypy controleerde 139 bestanden. [Mypy-log](../../../../../artifacts/verkoop-omslag-r1-f1-mypy.log) |

Het herstel wijzigt `backend/src/aimm/analytics/api.py`, `backend/tests/test_analytics.py` en dit verslag. De resultaten en run-ID’s hieronder horen bij de oorspronkelijke uitvoering vóór R1-F1.

## Gewijzigde methoderegels

| Regel | Uitgewerkt in bijlage A |
|---|---|
| A.3 | De verkoopmultiple en kₑ zijn kernaannames. Bij P/FCFE geldt de core-FCFE-referentie. kₑ bepaalt V0, de economische kruistoets en de omslag-kₑ. K(q) volgt uit q en de gekozen verkoop. |
| A.7 | Centrale verkoop gebruikt EV/EBITDA bij P0 op het laatst afgesloten boekjaar. De laagste bruikbare historische waarneming bepaalt de stressmultiple. De marktafhankelijke multiple heeft economische P[H] als kruistoets. Bij onbruikbare EV/EBITDA kiest de analist P/FCFE voor alle scenario's. FCFF vervalt bij een stabiele schuldpositie. |
| A.8 | De centrale Damodaran-sectorbèta zonder kascorrectie wordt herleverd met bruto D/E op marktwaarde inclusief leases en het wettelijke belastingtarief van het vestigingsland. De eigen regressie is kruistoets. De uitersten van de vier combinaties met en zonder kascorrectie en met netto en bruto D/E geven de kₑ-band. |
| A.9 | P/FCFE op H gebruikt één aankoopmultiple uit de basisopeningsbuffer. Dezelfde jaar-H-brug geeft de benodigde verkoopmultiple per scenario en de gemeenschappelijke gewogen omslagmultiple. |
| A.11 | De omslag-kₑ gebruikt dezelfde rastermethode als de omgekeerde groeitoets en varieert ook de discontovoet in de eindfase. Een variant met R_E = kₑ hoort bij elke analyse tot de gevoeligheden beschikbaar zijn. |

De vijf regels gelden voor ieder aandeel. [Statustabel in bijlage A](../../../../../project/aimm_mvp.md#statustabel)

## Uitvoering per meetbaar punt

| Punt | Uitkomst en bewijs |
|---|---|
| 1. Live-proef met gesloten leverancierstoegang | Exit 0 op bronversie `76ccd48bab816a7d364d4307e6055d8c72a4771c`. De proef bevestigde gesloten toegang en telde zowel vóór als na de analyses 7 imports en 7 leveringen. Er bleven 8 runs over. De run met een ontbrekende omzetverwijzing stopte vóór opslag. |
| 2. Economische regressie | Alle ongeronde V0-, P[H]- en Kₛ-waarden en de gewogen K(q) en IRR komen exact overeen met de uitvoer van opdracht 8. Beide opgeloste snapshotwaarden zijn gelijk aan opdracht 8, P0 €34,58 en 881.000.000 aandelen. |
| 3. Verkoopbrug | De herberekende EV/EBITDA van de gekozen verkoop kwam voor elk getoetst scenario tot op 0,01× overeen. In de P/FCFE-variant geeft de basis zowel bij verkoop op H als in de P/FCFE-toets €33,91, met een aankoopmultiple van 14,01999047619047619047619047619048×. |
| 4. Gewogen omslagpunten | Terugvullen via de CLI van 6,683540809290909378839460492000816×, bij een vaste stressmultiple van 5,54×, geeft K(q) €34,58. Economische verkoop met de ongeronde omslag-kₑ van 0,07642570207885421332283717061156416 geeft eveneens K(q) €34,58. |
| 5. kₑ bij multipleverkoop | De variant verhoogt kₑ van 5,97% naar 8,31%. De exacte proefinvoer met sectorbèta 0,70, bruto D/E 65% en belastingtarief 25,8% geeft een herleverde bèta van 1,03761. Gewogen K(q) €32,64, IRR 7,74% en stressverlies 39,66% bij P0 komen ongerond exact overeen. De economische P[H] in Basis verandert van €55,92 naar €36,73. |
| 6. EV/EBITDA, historie en gewogen oplossing | `test_ev_verkoop_en_omslag` geeft €34, 6,6× per scenario en 6,8× gewogen bij vaste stressverkoop. Terugvullen geeft K(q) = €40. De onbruikbare EBITDA, operationele leases en nettoschuld boven ondernemingswaarde blokkeren de verkoop en K(q) in `test_ev_verkoop_blokkeert_onbruikbare_waarden`. `test_historische_ev_band_neemt_alleen_positieve_ebitda_op` geeft een lege band met reden voor het onbruikbare jaar en 5×–5× na toevoeging van het bruikbare jaar. |
| 6. P/FCFE | `test_fcfe_verkoop_gebruikt_dezelfde_multiple_en_toets` geeft 6× en €25, ook bij negatieve EBITDA zonder EV-posten. `test_fcfe_verkoop_blokkeert_niet_positieve_fcfe` geeft de gevraagde statusreden bij FCFE nul of negatief. `test_fcfe_verkoop_blokkeert_onbruikbare_referentie_of_prijs` bevestigt dezelfde blokkade bij een onbruikbare referentie of negatieve verkoopprijs. |
| 6. Omslagstatussen | `test_gewogen_omslagmultiple_zonder_passende_maat` geeft **niet van toepassing** bij ontbrekende multipleverkoop en bij gemengde maten. `test_omslag_k_e_zoekt_boven_g_en_rekent_terug` vindt een oplossing boven g, geeft **niet van toepassing** zonder interval en meldt **geen oplossing in het interval** met uitsluitend ongeldige eindfasen. |
| 6. Runopslag en invoer | `test_vorige_runversies_blijven_ongewijzigd` toont een versie 2/2.0-run zonder omslagpunten; `herhaal` meldt de opgeslagen en huidige versies. De rij is bij beide controles gelijk gebleven. `test_verkoopverwijzing_zonder_minderheidsbelang_geeft_geen_run` meldt de verwijzing en bewaart nul rijen. `test_aannamebestand_leest_beide_multipleverkoopvormen` bewijst dat beide vormen via het JSON-contract leesbaar zijn. |
| 7. Aandeelneutrale methode | De vijf gewijzigde regels noemen geen aandeel. De historische band en beide nieuwe verkoopvormen werken met invoer uit het dossier en het scenario. |

## Regressie en varianten uit `toon`

Ahold, snapshot `634e15ad-b759-40c0-b792-d35adf32fa0f`, P0 **€34,58**, q **10%**, H **3 jaar**. De tabellen geven waarden uit `toon`, afgerond voor weergave. De log bevat de ongeronde waarden en statusredenen.

| Run | kₑ | K(q) | IRR | Stressverlies bij P0 | Gewogen omslagmultiple | Omslag-kₑ |
|---|---:|---:|---:|---:|---:|---:|
| Regressie | 5,97% | €45,27 | 21,00% | 19,62% | niet van toepassing | niet van toepassing |
| Margevariant | 5,97% | €40,88 | 16,72% | 19,62% | niet van toepassing | niet van toepassing |
| EV/EBITDA 6,36× | 5,97% | €33,05 | 8,22% | 24,04% | 6,62× | 7,64% |
| Stress 5,54× | 5,97% | €32,64 | 7,74% | 39,66% | 6,68× | 7,64% |
| Stress en kₑ-variant | 8,31% | €32,64 | 7,74% | 39,66% | 6,68× | 7,64% |
| P/FCFE op H | 5,97% | €29,45 | 3,79% | 54,10% | 17,24× | niet van toepassing |
| Teruggevulde multiple | 5,97% | €34,58 | 10,00% | 39,66% | 6,68× | 7,64% |
| Teruggevulde kₑ | 7,64% | €34,58 | 10,00% | 36,26% | niet van toepassing | niet van toepassing |

Per scenario staan V0, economische P[H], verkoop op H en Kₛ in euro, gevolgd door de omslagmultiple. Een streep in de laatste positie staat voor **niet van toepassing** bij economische verkoop.

| Run | Negatief | Bescheiden tegenvaller | Basis | Positief |
|---|---|---|---|---|
| Regressie | 23,59 / 24,27 / 24,27 / 21,24 / — | 44,49 / 45,84 / 45,84 / 40,02 / — | 54,13 / 55,92 / 55,92 / 48,68 / — | 65,28 / 68,02 / 68,02 / 58,68 / — |
| Margevariant | 23,59 / 24,27 / 24,27 / 21,24 / — | 44,49 / 45,84 / 45,84 / 40,02 / — | 44,35 / 45,61 / 45,61 / 39,90 / — | 65,28 / 68,02 / 68,02 / 58,68 / — |
| EV/EBITDA 6,36× | 23,59 / 24,27 / 22,75 / 20,09 / 9,29× | 44,49 / 45,84 / 33,39 / 30,67 / 6,99× | 54,13 / 55,92 / 37,81 / 35,07 / 6,29× | 65,28 / 68,02 / 41,69 / 38,90 / 5,76× |
| Stress 5,54× | 23,59 / 24,27 / 17,35 / 16,03 / 9,29× | 44,49 / 45,84 / 33,39 / 30,67 / 6,99× | 54,13 / 55,92 / 37,81 / 35,07 / 6,29× | 65,28 / 68,02 / 41,69 / 38,90 / 5,76× |
| Stress en kₑ-variant | 16,40 / 16,92 / 17,35 / 16,03 / 9,29× | 29,77 / 30,53 / 33,39 / 30,67 / 6,99× | 35,77 / 36,73 / 37,81 / 35,07 / 6,29× | 41,57 / 42,90 / 41,69 / 38,90 / 5,76× |
| P/FCFE op H | 23,59 / 24,27 / 12,35 / 12,28 / 47,71× | 44,49 / 45,84 / 27,68 / 26,38 / 19,55× | 54,13 / 55,92 / 33,91 / 32,14 / 15,36× | 65,28 / 68,02 / 39,21 / 37,04 / 12,85× |
| Teruggevulde multiple | 23,59 / 24,27 / 17,35 / 16,03 / 9,29× | 44,49 / 45,84 / 36,06 / 32,67 / 6,99× | 54,13 / 55,92 / 40,71 / 37,25 / 6,29× | 65,28 / 68,02 / 44,79 / 41,23 / 5,76× |
| Teruggevulde kₑ | 17,96 / 18,52 / 18,52 / 16,91 / — | 32,85 / 33,73 / 33,73 / 30,92 / — | 39,57 / 40,70 / 40,70 / 37,24 / — | 46,31 / 47,92 / 47,92 / 43,58 / — |

### Verklaring van de EV/EBITDA-verkoopprijzen

| Scenario | EBITDA (€ mld) | Bruto schuld (€ mld) | Cash (€ mld) | Beleggingen (€ mld) | Minderheidsbelang (€ mld) | Aandelen (mln) | Verkoop bij 6,36× | Verkoop met stressmultiple |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| negatief | 5,802 | 19,747 | 2,500 | 0,384 | 0,000 | 881 | €22,75 | €17,35 |
| bescheiden tegenvaller | 7,277 | 19,747 | 2,500 | 0,384 | 0,000 | 881 | €33,39 | €33,39 |
| basis | 7,889 | 19,747 | 2,500 | 0,384 | 0,000 | 881 | €37,81 | €37,81 |
| positief | 8,427 | 19,747 | 2,500 | 0,384 | 0,000 | 881 | €41,69 | €41,69 |

Bij 6,36× zijn de schuld-, cash-, beleggings- en minderheidsbrug en het aantal aandelen gelijk in de vier scenario’s. Daardoor verklaart het verschil in EBITDA de vier verkoopprijzen. De negatieve variant verlaagt vervolgens alleen de multiple van het negatieve scenario van 6,36× naar 5,54×. De gemeten uitkomsten van €33,05 voor K(q), 8,22% IRR en 39,66% stressverlies sluiten aan op de verwachting op haar weergegeven precisie.

### Run-ID’s

- Regressie · `8085d9e3-23ff-42a5-b458-e2e5cc53e5c0`
- Margevariant · `64c20e42-a3de-4777-904d-ba2c7a5a84e0`
- EV/EBITDA 6,36× · `1d2689b4-c234-490f-8cb1-52415f39d868`
- Stress 5,54× · `13428555-8743-42ee-a0e5-fcc77fe64c57`
- Stress en kₑ-variant · `175b4557-ffc3-4ee0-9cbf-778dfac4cdf0`
- P/FCFE op H · `ecbf8a3f-6108-410f-840f-592b2e5dfbaa`
- Teruggevulde multiple · `15a539dc-2e42-4b6b-b504-32b9796fe73b`
- Teruggevulde kₑ · `7676c555-0b5d-4429-8c9e-99aa9fecd41f`

[Volledige uitvoer van `toon` en de live-controles](../../../../../artifacts/verify-ahold-keten-live-20261122T215804Z.log)

## Gewijzigde bestanden

- Analytics. `contracts.py`, `api.py`, `valuation.py` en `returns.py` gebruiken één jaar-H-brug, leggen de verkoopaannames vast en berekenen de omslagpunten. `run_contracts.py` en `_run_input.py` lossen het optionele paar samen op uit het laatste afgesloten boekjaar en bewaren de bronverwijzingen.
- Application. `cli.py` toont de bestaande economische P[H] naast verkoop op H en toont de omslagpunten en hun statussen. `use_cases.py` voert de kruistoets uit met de opgeslagen jaar-H-posten of de jaarbrug van een oudere run.
- Methode en bewijs. `project/aimm_mvp.md`, `scripts/verify-ahold-keten-live.sh`, `backend/tests/test_analytics.py`, `backend/tests/test_runopslag_integration.py` en dit verslag.

## Uitgevoerde controles

| Commando | Resultaat |
|---|---|
| `sh scripts/verify-ahold-keten-live.sh` | Exit 0 in Compose-project `aimm-verify-20261122t215804z-b93318`. Log `artifacts/verify-ahold-keten-live-20261122T215804Z.log`. De proef heeft het wegwerpproject opgeruimd. |
| In `backend`, `uv run --locked pytest -q tests/test_analytics.py` | Exit 0, 80 geslaagd. Log `artifacts/verkoop-omslag-kerntests.log`. |
| `docker compose --env-file artifacts/.verkoop-omslag-integration.env -p aimm-run182-verkoop-test run --build --rm -T test pytest -q -m integration -p no:cacheprovider tests/test_runopslag_integration.py -k 'vorige_runversies or verkoopverwijzing'` | Exit 0, 2 geslaagd in een geïsoleerde testdatabase. Log `artifacts/verkoop-omslag-integratie.log`. |
| In `backend`, Ruff, `uv run --locked mypy` en `uv run --locked lint-imports` | Exit 0. Mypy controleerde 139 bestanden. Alle 13 importcontracten zijn intact. Log `artifacts/verkoop-omslag-statisch.log`. |
| `sh -n scripts/verify-ahold-keten-live.sh`, `git diff --check` en `sha256sum .ai/features/.archive/09-verkoop-omslag/spec.md` | Exit 0. De spec-hash is gelijk aan de vastgezette hash. |

<!-- promptmanager-loop-run-trace run=182 -->
## Runspoor looprun #182

Dit runspoor vat het opgeslagen bewijs van looprun #182 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 182
- Keten: `Implementation loop`
- Branch: `delivery/run-182-09-verkoop-omslag` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `0991bb9e0807`, spec `23cc3d2c6c21`

### Release

- Releasecommit: `f4096d62fb59`
- Mergecommit: `e5a956569d8b`
- Gedeployde commit: `e5a956569d8b`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `0991bb9e0807`, spec `23cc3d2c6c21`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `0991bb9e0807`, spec `23cc3d2c6c21`
- Eerdere controlerondes: 1

### Hoofdbranch

- Hoofdbranch `45110fa45280` samengevoegd vóór de review: merge `1bc8264c177e`
- Controles op het samengevoegde resultaat (item #2751): uitkomst green
- Hoofdbranch `c3ace24fce0c` samengevoegd vóór de review: merge `f4096d62fb59`
- Controles op het samengevoegde resultaat (item #2759): uitkomst green

### Reviews

- Reviewronde 1: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `aa6f65faa8fc`, spec `23cc3d2c6c21`, bevindingen: 1
  - hoog: Resultaat 3 vereist de kₑ waarbij de gewogen K(q) bij economische verkoop gelijk is aan P0, maar met H = N = 1, één aandeel per scenario, geen dividend of overtollige cash, terminale FCFE €0,08976, q = 10%, P0 = €40,80 en g = 2% meldt het interval \[1,9%, 2,4%\] ten onrechte ‘geen oplossing in het in…
  - Tegelijk met de controles (item #2751): controles green in 108 s, review in 182 s
- Reviewronde 2: rol `Loop: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `0991bb9e0807`, spec `23cc3d2c6c21`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #2759): controles green in 138 s, review in 53 s

### Acceptatieproeven

- Versie `f4096d62fb59`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-22 23:20:49: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
