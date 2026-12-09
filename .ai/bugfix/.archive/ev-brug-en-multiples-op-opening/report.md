# Exit-EV-brug en multiples bij P0

**Status:** open
**Methode met bron:** Kortlopende beleggingen volgen de automatische kwartaalopening (McKinsey *Valuation*, Koller e.a., H. 16; Damodaran, *Investment Valuation*, H. 17 en 18). Beleggingen bij terugval en minderheidsbelangen volgen het boekjaareinde.
**Doel:** Bij bruikbare kwartaalwaarde sluiten kortlopende beleggingen aan op automatische kas en schuld. Toon de grondslag per multiple bij P0. GOOGL en Ahold zijn proefgevallen.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) en [codestandaard](../../../../.claude/rules/coding-standards.md); bestaande mechanismen hergebruiken (`openingsdatum`, `op_kwartaalopening`, `_los_ev_posten_op`, `SnapshotInvoer.zoek`, `_historie`); `CALCULATION_VERSION` één stap omhoog; geen nieuw begrip, geen nieuw scherm.
**Vastgelegd:** 9 december 2026, uit [Audit fundament (AF-04, AF-12)](../../../../artifacts/audit-fundament/2026-12-09/verslag.md) en [Controle GOOGL](../../../../artifacts/controle/GOOGL-2026-12-09/verslag.md). Bouw na `ttm-zonder-periodestart` (beide raken `bij_p0.ev_ebitda`).

## Symptoom

1. **Exit-EV-brug mengt balansdatums (AF-04).** Bij GOOGL staan `opening.bruto_schuld` ($141,9 mrd) en `opening.cash` op 30 sep 2026, terwijl `_los_ev_posten_op` (`analytics/_run_input.py:601-638`) `ev_posten.kortlopende_beleggingen` dwingt op 31 dec 2025 ($96,1 mrd in plaats van $208,8 mrd volgens de 10-Q). De brug telt de schuld uit de obligatie-uitgifte van 2026 wel, de opbrengst niet.
2. **Multiples bij P0 mengen aandelen- en balansdatums (AF-12).** `run_output.py:334-354` rekent `bij_p0.kw` altijd met boekjaareinde-aandelen en mengt bij `bij_p0.ev_ebitda` zonder TTM peildatumaandelen met balans- en EBITDA-posten van het vorige boekjaar.

## Oorzaak

Spec 33 en spec 57 verplaatsten de opening en `ev_bij_p0` naar de kwartaalbalans, maar lieten `_los_ev_posten_op`, `eerste_analyse_prompt.py:169-171` en `_historie` (`run_output.py:334-354`) op de boekjaargrondslag. Bovendien kiest de agent de EV-posten zelf via snapshotverwijzingen, die de prompt op het laatste boekjaar vastlegt; de juiste balansdatum hangt dus van de agent af.

## Gewenst gedrag

1. **Automatische exit-EV-posten.** `_los_ev_posten_op` vult `ev_posten` zelf uit het snapshot; de agent levert geen verwijzingen meer en de prompt vraagt ze niet (`eerste_analyse_prompt.py:169-171`, `snapshotvariant.py`). `kortlopende_beleggingen` volgt `openingsdatum(snapshot)` (`op_kwartaalopening`), bij ontbrekende kwartaalwaarde het laatste boekjaareinde met voorbehoud. Daar komt ook `minderheidsbelangen` vandaan (spec 57 resultaat 4). Ontbreekt een post ook daar, dan geldt de bestaande weigering van EV/EBITDA-verkoop (`_run_input.py:808-811`), met de reden welke post ontbreekt. Verwijzingen in oude aannames blijven leesbaar; de code negeert ze.
2. **Grondslag per multiple bij P0.** In `_historie` gebruikt `bij_p0.kw` boekjaarwinst en peildatumaandelen (terugval: boekjaaraandelen met reden). `bij_p0.ev_ebitda` rekent met TTM-posten, kwartaalbalans en peildatumaandelen, of bij TTM-terugval volledig met boekjaarbalans, boekjaar-EBITDA en boekjaaraandelen.
3. **Rekenversie.** Verhoog `CALCULATION_VERSION` één stap.
4. **Wat Erwin daarna ziet.** Na **Nieuwe analyse** van GOOGL toont **Analyse** in de verkoopprijs kortlopende beleggingen van 30 sep 2026 en per multiple bij P0 de werkelijke grondslag.

## Acceptatie

- Per regel één normaal en één faalgeval in `backend/tests/test_opening_peildatum.py` en `backend/tests/test_analytics.py`:
  - zonder `ev_posten` van de agent vult de code `kortlopende_beleggingen` op de kwartaalopening ($208,764 mrd in het GOOGL-proefgeval) en `minderheidsbelangen` op het boekjaareinde; zonder kwartaalwaarde valt `kortlopende_beleggingen` terug op het boekjaareinde met voorbehoud; een agentverwijzing naar 31 dec 2025 verandert de uitkomst niet;
  - `bij_p0.kw` gebruikt boekjaarwinst en peildatumaandelen. Bij TTM-terugval gebruikt `bij_p0.ev_ebitda` boekjaaraandelen, boekjaarbalans en boekjaar-EBITDA.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `sh scripts/verify-ahold-keten-live.sh --acceptatie` met deze map bij `eersteanalyse` en `apitoon`. Log bij Aholds EV-variant gelijke brondatums voor kortlopende beleggingen, automatische kas en schuld, plus de grondslag per multiple bij P0.

## Beschermde invarianten

- Opgeslagen runs en snapshots blijven ongewijzigd en leesbaar; `projection.py` en de definitie van `ev_correctie` veranderen niet.

## Buiten deze opdracht

- Rentevoeten, bèta-herlevering en nettoschuld/EBITDA (`rentevoeten-en-nettoschuld`); langlopende verhandelbare beleggingen in de EV-brug (apart todo-item); de TTM-kwartaalketen (`ttm-zonder-periodestart`).

## Reparatie

**Oorzaak.** `_los_ev_posten_op` accepteerde alleen agentverwijzingen naar het laatste boekjaareinde, terwijl kas en schuld op de kwartaalopening openen. `_ev_bij_p0` gaf zonder kwartaalopening niets door, en `_historie` rekende `bij_p0.kw` met boekjaaraandelen. Bij TTM-terugval behield `_historie` de peildatumaandelen naast boekjaarbalans en boekjaar-EBITDA.

**Wijziging.**
- `_run_input._los_ev_posten_op` negeert `ev_posten` van de agent en vult beide posten uit het snapshot. `kortlopende_beleggingen` komt via `op_kwartaalopening` op `openingsdatum(snapshot)`. Ontbreekt de kwartaalwaarde, dan geldt het laatste boekjaareinde, met `voorbehoud` in de herkomst en in `beslissende_lacunes`. `minderheidsbelangen` komt van het boekjaareinde. Mist het snapshot een post, dan blijft `ev_posten` leeg. Een EV/EBITDA-verkoop wordt dan geweigerd met „EV/EBITDA-verkoop vereist ev_posten; het snapshot mist <post>”. Opgeslagen aannames met verwijzingen blijven leesbaar. Een eigenaarmarkering op `ev_posten` vervalt.
- `_ev_bij_p0` legt de peildatumaandelen altijd vast. De TTM-grondslag komt er alleen bij een kwartaalopening bij.
- `run_output._bij_p0` is uit `_historie` gehaald:
  - Bij beschikbare peildatumaandelen rekent `kw` met boekjaarwinst en die aandelen.
  - Zonder peildatumaandelen rekent `kw` met boekjaaraandelen en geeft de reden „aandelen per boekjaareinde <jaar>: …”.
  - `ev_ebitda` rekent met TTM, kwartaalbalans en peildatumaandelen. Zonder volledige TTM-waarden rekent het volledig met boekjaarwaarden en boekjaaraandelen.
- Prompt (`eerste_analyse_prompt.py`): de vraag naar `ev_posten` is weg. `snapshotvariant._HERLADEN` laadt geen `ev_posten` meer. De CLI-regel bij de multiples op H zegt niet meer „boekjaar”. `CALCULATION_VERSION` gaat van 17 naar 18.
- `scripts/verify-ahold-keten-live.sh` noemt deze map bij `eersteanalyse` en `apitoon` en zet de verwachte rekenversie op 18. Bij Aholds EV-variant (agentverwijzing naar 2025-12-28) logt de stap:
  - de brondatum van kas, schuld en kortlopende beleggingen, die gelijk moeten zijn;
  - de verwijzing van minderheidsbelangen;
  - per multiple bij P0 de periode, de waarde en de redenen.

**Bewijs.**
- `test_opening_peildatum.py::test_ttm_van_levering_tot_opgeslagen_analyse` (negen gevallen) geeft een agentverwijzing naar 2025-12-31 mee. Getoetst wordt:
  - `kortlopende_beleggingen` = $208,764 mrd op de kwartaalopening, en in het geval `beleggingen` de terugval naar $170 mrd met voorbehoud;
  - `minderheidsbelangen` = $3,4 mrd;
  - `bij_p0.kw` = 284,55 × 12,368 / 80;
  - bij TTM-terugval `bij_p0.ev_ebitda` met 12 mrd boekjaaraandelen.
- `test_opening_peildatum.py::test_ev_ebitda_verkoop_zonder_ev_post_noemt_de_ontbrekende_post` is het faalgeval van de EV-posten.
- `test_analytics.py::test_kw_bij_p0_zonder_peildatumaandelen_valt_terug_op_boekjaaraandelen_met_reden` is het faalgeval van de K/W.
- Zonder de fix falen alle drie (11 gevallen, waargenomen met de bronwijziging tijdelijk teruggedraaid). `sh scripts/check.sh` eindigde met „LAAG 1 GESLAAGD” (exit 0). De integratietests die `sh scripts/verify-select.sh main` noemt, gaven 108 passed. `sh scripts/verify-f2.6.sh` (geselecteerd door de tekstregel in `cli.py`) en de live-acceptatie heeft deze stap niet gedraaid.

**Niet gewijzigd.** De UI toont de kortlopende beleggingen in de horizonbrug als bedrag, zonder datum. De waarde is nu die van de kwartaalopening. Er is geen schermwijziging gedaan, zoals de opdracht vraagt.

### Herstel R1-F1, R1-F2 en R1-F3

- **R1-F1** (regel: Acceptatie, gelijke brondatums bij Aholds EV-variant).
  - Oorzaak: de EV-variant nam kas en schuld over als handmatige waarden uit `ahold-aannames.json`. Hun herkomst had daardoor geen `verwijzing`.
  - Wijziging: `maak_verkoopvariant` haalt in modus `ev` `opening.cash` en `opening.bruto_schuld` weg. AIMM vult ze dan automatisch uit de openingsdatum. De andere varianten blijven ongewijzigd.
  - De logregel per multiple noemt nu ook de aandelendatum en eist dat die er is.
- **R1-F2** (regel: Gewenst gedrag 2 en 4, de grondslag per multiple bij P0 zichtbaar in Analyse).
  - Oorzaak: de API gaf geen aandelenbasis per multiple. Het scherm leidde het label ‘boekjaar {jaar}’ af uit de EV-periode.
  - Wijziging in `_ev_bij_p0`: geeft ook `peildatum` en `jaareinde` door.
  - Wijziging in `run_output._bij_p0`: zet op `kw` en `ev_ebitda` de velden `periode` en `aandelen_datum`. Dat is de peildatum als de peildatumaandelen tellen, anders het boekjaareinde.
  - Wijziging in `security-analyses.tsx`: het scherm toont onder elke multiple ‘{periode} · aandelen per {datum}’ en het rijlabel ‘Bij P0’. Runs zonder `aandelen_datum` houden de oude weergave.
  - Ontwerp: `design.md` in deze map.
- **R1-F3** (regel: Acceptatie, normaal geval zonder `ev_posten` van de agent).
  - Wijziging: `test_ttm_van_levering_tot_opgeslagen_analyse` geeft in geval `ttm` geen `ev_posten` mee. De overige acht gevallen houden de agentverwijzing naar 2025-12-31. Beide paden toetsen dezelfde EV-posten via `_toets_ev_posten`.
  - Dezelfde test toetst nu ook de grondslag bij P0:
    - `kw.periode` = boekjaar 2025 en `kw.aandelen_datum` = peildatum;
    - `ev_ebitda.aandelen_datum` = peildatum bij TTM, en 2025-12-31 bij TTM-terugval.
- **Controles van deze stap:**
  - `sh scripts/check.sh` eindigde met „LAAG 1 GESLAAGD” (exit 0).
  - De integratietests die `sh scripts/verify-select.sh main` noemt: 108 passed.
  - `tsc --noEmit` en `eslint` op het scherm gaven exit 0.
  - Niet gedraaid: `sh scripts/verify-f2.6.sh` en de live-acceptatie.

### Herstel R2-F1

- **Regel:** Acceptatie, de log bij Aholds EV-variant moet gelijke brondatums tonen voor kortlopende beleggingen, automatische kas en schuld.
- **Oorzaak:** het vorige herstel liet `opening.cash` en `opening.bruto_schuld` weg uit de EV-variant. `runs._valideer_variant` eist een reden voor elk veld dat ten opzichte van de ouder verandert. Daardoor weigerde de variant met „Gewijzigde variantvelden vereisen een reden: opening.bruto_schuld, opening.cash”.
- **Wijziging:** in `scripts/verify-ahold-keten-live.sh` (modus `ev`) krijgen beide posten nu `{"waarde": OPENINGSVERWIJZING, "reden": …}`. Dat is hetzelfde mechanisme waarmee `snapshotvariant` een post naar de openingsdatum laat wijzen. `los_op` vult zo'n post automatisch uit de openingsdatum, met verwijzing en bronnen in de herkomst. De variant draagt daarbij een reden. Productcode is niet gewijzigd.
- **Bewijs:**
  - Een directe aanroep van `_valideer_variant` met de Ahold-aannames accepteert de EV-variant met `OPENINGSVERWIJZING` en reden.
  - Dezelfde aanroep accepteert ook de stressvariant met handmatige kas op die EV-ouder.
  - Een weggelaten post geeft de gereproduceerde weigering.
  - `sh scripts/check.sh` eindigde met „LAAG 1 GESLAAGD” (exit 0).
  - De live-acceptatie heeft deze stap niet gedraaid.

<!-- promptmanager-loop-run-trace run=408 -->
### Runspoor looprun #408

Dit runspoor vat het opgeslagen bewijs van looprun #408 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 408
- Keten: `Bugfixlus`
- Branch: `delivery/run-408-ev-brug-en-multiples-op-opening` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `7add9b4452e4`, spec `50cde3eeb8c7`

#### Release

- Releasecommit: `aa8997fdb246`
- Mergecommit: `7497e02e066f`
- Gedeployde commit: `7497e02e066f`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`
- Testdienst hergebruikt van item #7508 (basis `063203e8a409`): `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_onderbouwing_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`, `sh scripts/verify-f2.6.sh`
- Opdracht `sh scripts/check.sh 063203e8a409eba33b5d66f020e225a0c3788dd1`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `7add9b4452e4`, spec `50cde3eeb8c7`
- Eerdere controlerondes: 2

#### Hoofdbranch

- Hoofdbranch `a004e1c4710f` samengevoegd vóór de review: merge `aa8997fdb246`
- Controles op het samengevoegde resultaat (item #7516): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `6be59360de00`, spec `50cde3eeb8c7`, bevindingen: 3
  - hoog: De Ahold-EV-variant behoudt de handmatige kas en schuld uit 'ahold-aannames.json:19-25', waardoor hun herkomst alleen een reden bevat en de nieuwe datumcontrole bij 'opening.cash' stopt met de gereproduceerde 'KeyError('verwijzing')' voordat zij de drie gelijke automatische brondatums en de grondsl…
  - hoog: In het gereproduceerde GOOGL-proefgeval gebruikt de K/W na reparatie 12,368 miljard peildatumaandelen en boekjaarwinst, terwijl Analyse alleen ‘boekjaar 2025’ toont en bij TTM-terugval zelfs de hele P0-rij zo labelt, waardoor Erwin de werkelijke aandelenbasis per multiple niet kan zien.
  - laag: De gevraagde normale regressietest zonder 'ev\_posten' ontbreekt, want de test die de opgeslagen exitposten controleert geeft altijd oude agentverwijzingen mee en de integratietest zonder die verwijzingen toetst alleen EV/EBITDA bij P0, terwijl het GOOGL-proefgeval bij een aparte uitvoering zonder v…
  - Tegelijk met de controles (item #7499): controles green in 105 s, review in 201 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `a3631ef4f167`, spec `50cde3eeb8c7`, bevindingen: 2
  - hoog: Het herstel verwijdert Aholds handmatige kas en schuld zonder wijzigingsreden, waardoor de bestaande variantvalidatie de EV-variant weigert voordat de proef de drie gelijke automatische brondatums en de P0-grondslagen kan loggen, zoals 'artifacts/verify-ahold-keten-live-20261209T154747Z.log:719-724…
  - hoog: Het herstel gebruikt de snapshotpeildatum als datum van de aandelenstand, waardoor Analyse bij Aholds K/W aantoonbaar ‘aandelen per 20 nov 2026’ rendert terwijl de gebruikte 881 miljoen aandelen de EODHD-kwartaalstand van 30 sep 2026 zijn die als peildatumbasis dient, zoals 'artifacts/verify-ahold-…
  - Tegelijk met de controles (item #7508): controles green in 94 s, review in 251 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `7add9b4452e4`, spec `50cde3eeb8c7`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #7516): controles green in 7 s, review in 135 s

#### Acceptatieproeven

- Versie `aa8997fdb246`: AFKEUREN

#### Eigenaarsbesluiten

- 2026-12-09 16:58:54: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
