# Eerste-analysetests snoeien

**Status:** open
**Doel:** de integratietests van de eerste analyse houden alleen de essentiële controles, zodat de servercontroles
van elke lusronde korter worden zonder dat een essentiële garantie onbewaakt raakt. Dat ondersteunt elke opdracht:
de integratietests bepalen de duur van de servercontroles.
**Vereiste kwaliteit:** [testing.md](../../../../.claude/rules/testing.md): alleen essentiële tests, per regel één
normaal en één faalgeval, op de goedkoopste plek; geen tests voor presentatie, teksten, randgevallen of triviaal
gedrag. Alleen `backend/tests/test_eerste_analyse_integration.py` verandert; geen productcode, geen nieuwe test.
Specreview 293 review_1 en de review van run 349 (R1-F2) verwerkt.
**Vastgelegd:** 7 december 2026, na de meting van de servercontroles (besluit Erwin: "Eerste-analysetests toetsen",
daarna "Opdracht schrijven").

## Symptoom

De servercontroles duren in de lus 99–153 s per ronde (runs 347 en 348); de integratietests bepalen die duur (pytest
76–102 s in de lus, 59–68 s los). Van de 20 traagste integratietests staan er 11 in
`test_eerste_analyse_integration.py` (3–7 s elk). Het bestand heeft 12 tests in 22 varianten.

## Oorzaak

Het bestand toetst naast de keten ook rekenregels die de unittests al dekken, faalpaden die een ander
integratiebestand al dekt, gelijktijdige POSTs en presentatie (PDF-tekst, stappenlijst), elk via een volledige
eerste analyse met database.

## Gewenst gedrag

1. **Acht varianten blijven**, elk voor een essentiële garantie:
   - `test_api_toegang_opslag_en_herstel` met `weigeringen=0`: toegang (401/403) en een opgeslagen, herhaalbare run;
   - `test_eerste_analyse_tot_aanbeveling_en_pdf` met `mislukt=False`: de keten tot advies en PDF;
   - `test_nieuwste_opgeslagen_run_na_1000_2000_1000_of_fout` met `laatste="fout"`: het advies start pas na de commit,
     op de nieuwste run;
   - `test_opslagfout_rolt_run_terug`: geen halve run bij een opslagfout;
   - `test_onderbroken_opdracht_na_herstart_opnieuw_een_run` met `opstartherstel_mislukt=False`: herstel na een
     herstart, zonder dubbele run;
   - `test_gekozen_horizon_via_api_en_opslag`: horizon 3 geeft een run met `h` = 3 (spec 36); van de ongeldige
     waarden blijft alleen horizon 4 met 422;
   - `test_replay_promptinterval_via_eerste_analyse` met alleen `pad="fout"`: het enige faalgeval van de regel dat
     `k_e_zoekinterval` een waarde met een reden vereist (drie weigeringen, geen run), zonder de promptcontroles van
     `IntervalSchrijver`;
   - `test_dividendschaal_via_api_en_opslag` met alleen `pad="tekort"`: de API geeft het financieringstekort
     (872872012) in de redenen van de IRR terug, zoals run 303 vastlegde (review run 349, R1-F2).
   De parametrisering van deze varianten verdwijnt.
2. **In de ketentest vervallen de presentatiecontroles**: de PDF-tekst (`pdftotext` en de adviesteksten per pagina),
   de stappenlijst, de gemeten duren en de controles binnen `KetenSchrijver` (die dekt
   `test_nieuwste_opgeslagen_run_…` al). De controles op runs, herhaalbaarheid, ongewijzigd snapshot, adviesstatus en
   een PDF met status 200 blijven.
3. **Veertien varianten vervallen**, met waar de garantie al bewaakt wordt:
   - `test_basislijn_via_provider_api_en_opslag` (3): `test_basislijn.py` en `test_eerste_analyse.py`;
   - `test_dividendschaal_via_api_en_opslag` met `pad="fout"` en `pad="herstel"`: `test_eerste_analyse.py` (r. 1523
     en `test_totaaldividend_wordt_geen_geslaagde_eerste_analyse`) en `test_analytics.py` (r. 446);
   - `test_eerste_analyse_tot_aanbeveling_en_pdf` met `mislukt=True`: `test_aanbevelingsopdracht_integration.py`;
   - `test_replay_promptinterval_via_eerste_analyse` met `pad="geldig"`: de intervaltests met reden in
     `test_eerste_analyse.py` (r. 609 en 1231);
   - `test_overlappende_posts_starten_alleen_bij_actieve_afronding` (2) en
     `test_overlappende_start_na_afgeronde_run_rolt_terug`: randgeval voor een tool met één gebruiker;
   - `test_start_noemt_peildatum_van_nieuwer_snapshot_uit_ander_tabblad`: presentatie; de keuze van het nieuwste
     snapshot staat in `test_eerste_analyse.py::test_nieuwste_snapshot_en_geen_actualiteitspoort`;
   - de overige varianten (`weigeringen=3`, `laatste="hergebruik"`, `opstartherstel_mislukt=True`): randgevallen
     van een bewaakte garantie.
   Hulpfuncties en imports die daarna niemand meer gebruikt, gaan mee.
4. **Wat Erwin daarna ziet:** niets in AIMM zelf; in het dashboard duren de servercontroles van een lusronde met
   een wijziging die deze tests raakt naar schatting ongeveer 10 s korter.

## Acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `test_eerste_analyse_integration.py` bevat precies de acht varianten uit punt 1, zonder parametrisering, en geen
  ander testbestand verandert. De commit verkleint het aantal testmethoden.
- Het verslag noemt de pytest-duur van dit bestand vóór en na (`--durations` of de som van zijn tests), gemeten in
  dezelfde omgeving.

## Beschermde invarianten

- Geen productcode, fixture buiten dit bestand of andere test verandert.
- Elke garantie uit punt 1 houdt haar controle.

## Buiten deze opdracht

- De andere integratiebestanden (zoals de markt- en marktgegevenstests in de top 20); die vragen een eigen toets.
- De opbouw van de acceptatieomgeving tijdens de servercontroles; dat hoort in PromptManager.
- Twee gelijktijdige starts (bijvoorbeeld uit twee tabbladen) zijn na deze opdracht niet meer door een test bewaakt.

## Reparatie

**Oorzaak:** `backend/tests/test_eerste_analyse_integration.py` draaide naast de keten rekenregels, faalpaden,
gelijktijdige POSTs en presentatie elk via een volledige eerste analyse met database (12 tests, 22 varianten).

**Wijziging:** alleen dit testbestand.
- De acht varianten uit punt 1 blijven, zonder parametrisering. Horizon toetst van de ongeldige waarden alleen 4
  (422); het promptinterval alleen het kale interval (drie weigeringen, geen run) met de gewone `Schrijver`; de
  dividendschaal alleen het tekort (872872012 in de opslag en in de IRR-redenen van de API).
- De ketentest houdt runs, herhaalbaarheid, ongewijzigd snapshot, adviesstatus `gereed` en PDF-status 200.
  `KetenSchrijver` zet alleen nog de uitkomst van het advies op de modelzone van de run (nodig voor een geldig
  advies); de PDF-tekst, stappenlijst, duren en de controles tijdens het advies zijn weg.
- Vervallen: de basislijntest (3), dividend `fout`/`herstel`, keten `mislukt=True`, interval `geldig`, de drie
  overlaptests, de peildatumtest en de varianten `weigeringen=3`, `laatste="hergebruik"` en
  `opstartherstel_mislukt=True`. Mee weg: `_basislijnlevering`, `IntervalSchrijver`, `_laatste_uitkomsten`,
  `_toets_gewogen_omslag`, de weigeringenlogica van `Schrijver` en de ongebruikte imports
  (o.a. `ADVIESTEKSTEN`, `pdftotext`/`subprocess`, threads).
- Diff: 69 regels erbij, 590 eraf; 12 → 8 testmethoden.

**Bewijs:** geen nieuwe test (de opdracht verbiedt die). `ruff format`, `ruff check` op het bestand en `mypy`
(234 bestanden) zijn groen. Duur van dit bestand, gemeten met
`docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider --durations=0
tests/test_eerste_analyse_integration.py` in dezelfde worktree-omgeving:

| | Varianten | pytest-totaal | Som setup+call+teardown |
|---|---|---|---|
| Vóór (bron `3b04e1c7`) | 22 passed | 51,48 s | 48,7 s |
| Na | 8 passed | 19,90 s | 16,9 s |

Logs: `artifacts/eerste-analyse-voor.log` en `artifacts/eerste-analyse-na.log` (buiten Git).

### Herstel R1-F1

**Oorzaak:** de eerste reparatie schrapte in de ketentest ook de controle op de opgeslagen aanbeveling. Wat bleef
(adviesopdracht `gereed` en PDF-status 200) slaagt ook zonder advies, omdat `rapport.py` (r. 45–51) dan een PDF op
de modelzone maakt. Zo was de garantie "de keten tot advies" uit punt 1 niet meer bewaakt.

**Wijziging:** `test_eerste_analyse_tot_aanbeveling_en_pdf` toetst weer dat de nieuwste run een opgeslagen,
onderbouwd advies teruggeeft: `detail["aanbevelingen"][0]["onderbouwing"]` bevat minstens `kwaliteitsoordeel`,
`kans` en `risico` (de bestaande controle uit de bronversie, ongewijzigd teruggezet). Geen andere wijziging.

**Bewijs:** de controle faalt zonder aanbeveling (lege lijst geeft een `IndexError`) en zonder onderbouwing. `ruff
format --check`, `ruff check` op het bestand en `mypy` (234 bestanden) zijn groen; de test zelf heb ik niet gedraaid.

<!-- promptmanager-loop-run-trace run=350 -->
### Runspoor looprun #350

Dit runspoor vat het opgeslagen bewijs van looprun #350 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 350
- Keten: `Bugfixlus`
- Branch: `delivery/run-350-eerste-analysetests-snoeien` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `bbda952b6a4e`, spec `affd0649c767`

#### Release

- Releasecommit: `e985b50f056e`
- Mergecommit: `80e426816928`
- Gedeployde commit: `80e426816928`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_eerste_analyse_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`
- Testdienst hergebruikt van item #6485 (basis `0877766dd73c`): geen
- Opdracht `sh scripts/check.sh 0877766dd73ce39c6cac5cfb70a4a1c2487905a9`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `bbda952b6a4e`, spec `affd0649c767`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_eerste_analyse_integration.py tests/test_market_integration.py tests/test_marktgegevens_integration.py`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `bbda952b6a4e`, spec `affd0649c767`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `ec29e59537d6`, spec `affd0649c767`, bevindingen: 1
  - hoog: Bij een geslaagde eerste analyse moet de nieuwste run een opgeslagen, onderbouwd advies teruggeven, maar sinds de reparatie kan de ketentest groen worden met status 'gereed' en een lege lijst 'aanbevelingen', omdat 'rapport.py:45–51' ook zonder advies een PDF op basis van de modelzone laat maken.
  - Tegelijk met de controles (item #6485): controles green in 70 s, review in 102 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `bbda952b6a4e`, spec `affd0649c767`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #6492): controles green in 50 s, review in 43 s

#### Acceptatieproeven

- Versie `e985b50f056e`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-08 00:48:17: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
