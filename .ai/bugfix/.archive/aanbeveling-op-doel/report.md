# Aanbeveling op doel

**Status:** open
**Review:** specreview 293 ronde 1 (0 Hoog, 1 Midden, 4 Laag) verwerkt; methodebron toegevoegd na audit fundament (AF-02, AF-07).
**Methode met bron:** bedrijfskwaliteit blijkt uit rendement op geïnvesteerd kapitaal (NOPAT / geïnvesteerd
kapitaal), marges, kasconversie en vrije kasstroom per aandeel, beoordeeld over de cyclus (McKinsey & Company,
Koller e.a., *Valuation*, de hoofdstukken over waardecreatie en ROIC; Aswath Damodaran, *Return on Capital (ROC),
Return on Invested Capital (ROIC) and Return on Equity (ROE): Measurement and Determinants*, 2007). Het geïnvesteerd
kapitaal volgt de financieringsbenadering: eigen vermogen plus minderheidsbelangen plus nettoschuld inclusief
leases, consistent met EBIT na leaseafschrijving.
**Doel:** de aanbeveling beantwoordt twee vragen voor elk aandeel: is dit een goed bedrijf, en is de prijs goed. Zij
krijgt daarvoor de kwaliteitsmaatstaven uit het snapshot en een doel, in plaats van regels die het oordeel tot één
kasstroomvergelijking versmallen.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes): kwaliteit komt uit het doel van de agent, niet
uit nog een regel; eerst wat weg kan. Bestaande mechanismen: de leesdeclaratie (`analytics/leesbehoefte.py`), de
run-uitvoer, de prompt in `application/aanbeveling_prompt.py` en haar validatie. Geen nieuw scherm, geen nieuwe
poort; het advies blijft oordeel (O).
**Vastgelegd:** 9 december 2026, na de controle van ASML (besluit Erwin: "Bugfixrapport eerst").

## Symptoom

ASML, run `667bf5e0`, rapport p. 1 en 3: Kwaliteit, Kans en Risico citeren alle drie "EUR 7,009 mrd
Q3-balansbijdrage / EUR 12,0497 mrd gerealiseerde FCF 2025 = 58,2%", één keer als argument voor en één keer tegen;
"Nog geen deeloordelen". Rendement op kapitaal (circa 93%), EBIT-marge (36,9%), kasconversie en vrije kasstroom per
aandeel komen niet voor. Bij Apple en Ahold had het kwaliteitsoordeel dezelfde vorm.
[Controle ASML, M4 en §8](../../../../artifacts/controle/ASML-2026-12-08/verslag.md) (lokaal).

## Oorzaak

1. **De prompt krijgt de maatstaven niet.** De run rekent per boekjaar al omzetgroei, EBIT-marge, underlying marge,
   nettoschuld/EBITDA en vrije kasstroom uit (`historie.boekjaren[].maatstaven`, met `cash_fcf` via
   `kasbrug.gerealiseerd`; `analytics/run_output.py`), en het rapport leest ze. `vraag` en `_feiten` (r. 105) geven
   daaruit niets door: alleen vrije kasstroom, dividend en inkoop van het laatste jaar. Kasconversie, vrije kasstroom
   per aandeel, rendement op kapitaal en de cyclus ontbreken in de run.
2. **Regels versmallen het oordeel.** De prompt laat een gebeurtenis afwegen tegen de gerealiseerde vrije kasstroom
   "als enige noemer" en schrijft voor dat "elk van deze drie velden … dezelfde gerealiseerde kasstroom" gebruikt, met
   per veld een voorschrift. Die vorm komt uit Ahold (één gebeurtenis, de cyberaanval) en is na Apple vastgezet
   (bugfix `kwaliteit-tegen-gerealiseerde-fcf`, run 375). De prompt telt ruim veertig instructies; geen ervan zegt wat
   een goed bedrijf is.

## Gewenst gedrag

1. **Ontbrekende maatstaven in de bestaande historie.** `_jaarmaatstaven` krijgt per boekjaar kasconversie
   (`cash_fcf` / nettowinst) en vrije kasstroom per aandeel (`cash_fcf` / aandelen op jaareinde); geen tweede
   berekening van de vrije kasstroom. Naast `kw_band` en `ev_band` komen twee samenvattingen:
   - **rendement op geïnvesteerd kapitaal**, laatste boekjaar: EBIT × (1 − belastinglast / resultaat vóór belasting)
     / (eigen vermogen + minderheidsbelangen + bruto schuld − liquide middelen − kortlopende beleggingen);
   - **cyclus**, over alle boekjaren in het snapshot: het aantal boekjaren, de laagste, gemiddelde (rekenkundig) en
     hoogste EBIT-marge, het aantal jaren met omzetdaling en de grootste omzetdaling van een eerdere top tot een
     later jaar. Zo tonen de cijfers zelf of een bedrijf stabiel of cyclisch is, zonder typelabel.
   Een ontbrekende invoer, een noemer ≤ 0 of minder dan drie boekjaren geeft een maat met reden. `eigen_vermogen`
   komt als niet-verplichte regel (`alle_jaareinden`) in de leesdeclaratie; de andere begrippen staan er al. Geen
   begrip wordt verplicht.
2. **Prompt.** `M.kwaliteit` is een selectie uit `run.uitvoer.historie`: de jaarmaatstaven, het rendement op kapitaal
   en de cyclus. Vervallen: de passage "Zet bij een eenmalige gebeurtenis … als die er is." en de passage "Elk van
   deze drie velden … en ga door.". In de plaats: "Kwaliteitsoordeel: is dit een goed bedrijf?
   Onderbouw met M.kwaliteit en vergelijkbare jaarcijfers; schommelen marge of omzet, beoordeel kwaliteit en prijs
   door de cyclus heen en niet op het laatste jaar, en noem hoeveel jaren de reeks dekt. Kans en Risico: wat kan het
   rendement verbeteren of schaden, met de passages; geef elk veld een eigen argument. Weeg een gebeurtenis zo nodig
   af tegen M.kasbrugtoets.gerealiseerd." Blijven: de zin over de maatstaf van het passagebedrag ("Noem de maatstaf
   … een jaarlijkse last."), vorm, bronnen, eenheden, "Verzin geen getal.", afwijking met bron en "KOPEN alleen bij
   q gehaald".
3. **Wat Erwin ziet.** Na een nieuw advies noemt Kwaliteit in Analyse en rapport een kwaliteitsmaatstaf met haar getal
   en ontwikkeling (bij ASML de marge), en geven Kans en Risico elk een eigen argument.

## Acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Eenheidstest maatstaven met de snapshotwaarden van ASML 2025 (EBIT 12.054,0; resultaat vóór belasting 12.158,7;
  belasting 2.162,4; nettowinst 9.609,4; OCF 13.826,5; capex 1.573,6; rente buiten CFO 114,5; leasebetalingen 88,7,
  kasbasis "leases buiten CFO: ja"; eigen vermogen 19.612,2; minderheidsbelangen 0; schuld 4.390,9; kas 12.916,0;
  kortlopende beleggingen 405,9; aandelen 387,0 mln): rendement op kapitaal 92,78%, kasconversie 125,39%, vrije
  kasstroom per aandeel €31,14; tolerantie 0,01 procentpunt en €0,01. Faalgeval: een noemer ≤ 0 geeft een maat met
  reden, geen getal.
- Eenheidstest cyclus met omzet en EBIT van ASML 2019–2025 uit het snapshot (omzet 11.820,0; 13.978,5; 18.611,0;
  21.173,4; 27.558,5; 28.262,9; 32.667,3; EBIT 2.716,7; 4.243,8; 7.043,9; 7.321,0; 9.511,9; 9.937,1; 12.054,0 mln):
  7 boekjaren, EBIT-marge laagste 22,98% (2019), gemiddeld 33,19%, hoogste 37,85% (2021), 0 jaren met daling,
  grootste daling 0%. Een reeks met omzet 100, 120, 90, 110 geeft 1 jaar met daling en grootste daling −25%;
  twee boekjaren geven een maat met reden.
- `test_aanbevelingsopdracht.py`: de prompt bevat `M.kwaliteit` en niet meer "als enige noemer" of "dezelfde
  gerealiseerde kasstroom"; zonder maatstaven noemt zij de reden.
- Live: `sh scripts/verify-ahold-keten-live.sh --acceptatie`. De bouw zet `aanbeveling-op-doel` bij de stappen
  `eersteanalyse` en `aanbeveling` in de stappentabel. De proef toetst in de run van `eersteanalyse` (met kasbasis)
  dat de historie kasconversie, rendement op kapitaal en cyclus bevat, en dat het advies `gereed` is. Erwin opent
  **Ahold → Analyse** en leest of Kwaliteit een kwaliteitsmaatstaf met getal noemt en Kans en Risico elk een eigen
  argument geven.

## Beschermde invarianten

- Modeluitkomsten (koopgrens, IRR, modelzone) veranderen niet; opgeslagen runs en aanbevelingen blijven gelijk. Een
  aandeel zonder eigen vermogen komt even ver als nu.

## Buiten deze opdracht

- Basislijn en verkoopwaardering op cijfers gemiddeld over de cyclus en een langere historie (todo, aanleiding
  Micron); een typelabel per aandeel.
- Klantvooruitbetalingen en omzet naar regio of klant als begrip (eigen opdracht na M3 van de controle); de
  eindmultiple per scenario (spec 56); capex en stelsel (spec 55); de maatstaven op het scherm tonen.
- Vrije kasstroom per aandeel vergelijken over een splitsing heen.

## Reparatie

**Oorzaak.** De run rekende per boekjaar al maatstaven uit, maar `vraag` gaf ze niet aan de
aanbeveling door, en kasconversie, vrije kasstroom per aandeel, rendement op kapitaal en cyclus
bestonden niet. De prompt dwong elk oordeelsveld tot één vergelijking met de gerealiseerde vrije
kasstroom.

**Wijziging.**
- `analytics/run_output.py`: `_jaarmaatstaven` krijgt de kasbasis en zet naast `cash_fcf`
  (dezelfde `kasbrug.gerealiseerd`) `kasconversie` (`cash_fcf` / nettowinst) en
  `fcf_per_aandeel` (`cash_fcf` / aandelen op jaareinde). De historie krijgt
  `rendement_op_kapitaal` (laatste boekjaar, financieringsbenadering) en `cyclus` (aantal
  boekjaren, laagste/gemiddelde/hoogste EBIT-marge met jaar, jaren met omzetdaling, grootste
  daling vanaf een eerdere top). Ontbrekende invoer, een noemer ≤ 0 of minder dan drie boekjaren
  geeft status `niet van toepassing` met reden. Modeluitkomsten blijven ongemoeid.
- `analytics/leesbehoefte.py`: `eigen_vermogen` als niet-verplichte regel voor `alle_jaareinden`.
- `application/aanbeveling_prompt.py`: `M.kwaliteit` is de selectie uit `run.uitvoer.historie`
  (jaarmaatstaven per boekjaar, rendement op kapitaal, cyclus); zonder boekjaren de opgeslagen
  status en reden. De twee passages over de enige noemer en dezelfde gerealiseerde kasstroom zijn
  vervangen door de tekst uit Gewenst gedrag 2, met één zin dat een ontbrekende maatstaf haar
  opgeslagen reden noemt.
- `scripts/verify-ahold-keten-live.sh`: `aanbeveling-op-doel` staat bij `eersteanalyse` en
  `aanbeveling`; in `eersteanalyse` maakt de proef een Ahold-run met historische kasbasis
  2024–2025 en toetst dat elk boekjaar kasconversie en vrije kasstroom per aandeel draagt, dat
  rendement op kapitaal een status heeft en dat de cyclus bruikbaar is (≥ 3 boekjaren). De stap
  `aanbeveling` toetst al dat het advies `gereed` is.

**Bewijs.**
- `test_analytics.py::test_kwaliteitsmaatstaven_asml_2025_en_noemer_nul`: ASML 2025 via
  `_historie` geeft rendement op kapitaal 92,78%, kasconversie 125,39%, €31,14 per aandeel;
  liquide middelen 30.000 geeft "Geïnvesteerd kapitaal is niet positief.".
- `test_analytics.py::test_cyclus_asml_2019_2025_daling_en_te_korte_reeks`: 7 boekjaren, marge
  22,98% (2019) / 33,19% / 37,85% (2021), 0 dalingen; 100-120-90-110 geeft 1 daling en −25%;
  twee boekjaren geven een reden.
- `test_aanbevelingsopdracht.py`: de prompt bevat `M.kwaliteit` en niet "als enige noemer" of
  "dezelfde gerealiseerde kasstroom"; `M.kwaliteit` draagt de jaarmaatstaven, het rendement en
  de cyclus; zonder historie de reden "Geen afgesloten boekjaar in het snapshot.".
- `sh scripts/check.sh`: exit 0, "LAAG 1 GESLAAGD" (299 passed). Integratietests
  `test_runopslag_integration.py`, `test_aanbevelingsopdracht_integration.py`,
  `test_nieuwe_analyse_integration.py`, `test_eerste_analyse_integration.py`: 17 passed. De
  live-ketenproef is niet door deze stap gedraaid.

### Herstel R1-F1 en R1-F2

**R1-F1, oorzaak.** De controle van de kwaliteitsmaatstaven stond in `stap_eersteanalyse` en sloeg
daar een Ahold-run op. Daarna vereist dezelfde stap in de acceptatie dat Ahold nog geen analyse
heeft, zodat de eigenaar de eerste analyse in de browser start; de proef brak daar af.
**Wijziging.** Het blok is weg uit `stap_eersteanalyse`. In `stap_aanbeveling` krijgen de
Ahold-aannames voor deze opdracht de historische kasbasis 2024–2025 (in een kopie onder
`$scratch`), en na `controleer_aanbeveling` toetst de proef op de run van het advies: opdracht
`gereed`, historische kasbasis in de opgeloste invoer, kasconversie en vrije kasstroom per aandeel
per boekjaar, een status voor rendement op kapitaal en een bruikbare cyclus (≥ 3 boekjaren). Zo
gelden kwaliteitsmaatstaven en gereed advies voor dezelfde run, en heeft Ahold vóór de stap
`aanbeveling` geen analyse.

**R1-F2, oorzaak.** `Runs.herhaal` rekent een opgeslagen run opnieuw met de huidige code. Een run
van vóór deze reparatie (rekenversie 22, contract 3.0) mist de vier nieuwe velden, dus de
herhaling meldde verschillen terwijl de modeluitkomsten gelijk zijn.
**Wijziging.** Zoals `met_eindmultiple` krijgt `bereken_run` de vlag `met_kwaliteit`; zonder vlag
laat zij `rendement_op_kapitaal`, `cyclus`, `kasconversie` en `fcf_per_aandeel` weg
(`KWALITEIT_HISTORIE`, `KWALITEIT_JAAR`). `herhaal` zet de vlag uit als de opgeslagen historie geen
`cyclus` heeft.
**Bewijs.** `test_runopslag.py::test_herhaal_run_van_voor_de_kwaliteitsmaatstaven_geeft_geen_verschillen`:
een run met één boekjaar, met en zonder de nieuwe velden, herhaalt met nul verschillen. Met de vlag
vast op aan faalt de test met vier verschillen, waaronder
`historie.boekjaren[0].maatstaven.fcf_per_aandeel`. `sh scripts/check.sh`: exit 0, "LAAG 1
GESLAAGD" (300 passed); `test_runopslag_integration.py` en `test_nieuwe_analyse_integration.py`:
7 passed; `sh -n scripts/verify-ahold-keten-live.sh`: geldig. De live-ketenproef is niet door deze
stap gedraaid.

<!-- promptmanager-loop-run-trace run=422 -->
### Runspoor looprun #422

Dit runspoor vat het opgeslagen bewijs van looprun #422 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 422
- Keten: `Bugfix`
- Branch: `delivery/run-422-aanbeveling-op-doel` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `fe74405b4c06`, spec `b021b255ecf6`

#### Release

- Releasecommit: `41651c9f7446`
- Mergecommit: `ba339f533d21`
- Gedeployde commit: `ba339f533d21`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_aanbevelingsopdracht_integration.py`, `tests/test_activiteit.py`, `tests/test_boekjaren_integration.py`, `tests/test_document_delete_integration.py`, `tests/test_document_text_integration.py`, `tests/test_document_url_integration.py`, `tests/test_document_volledig_verwijderen_integration.py`, `tests/test_documentcijfers_integration.py`, `tests/test_documents_integration.py`, `tests/test_eerste_analyse_integration.py`, `tests/test_esef_import_integration.py`, `tests/test_esef_leidend_integration.py`, `tests/test_evidence_integration.py`, `tests/test_identity_integration.py`, `tests/test_import_http_integration.py`, `tests/test_keuze_snapshot_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_marktinvoer_integration.py`, `tests/test_nieuwe_analyse_integration.py`, `tests/test_opening_peildatum.py`, `tests/test_reporting_identity_integration.py`, `tests/test_runopslag_integration.py`, `tests/test_sec_feiten_integration.py`, `tests/test_security_delete_integration.py`, `tests/test_seed_integration.py`, `tests/test_sensitivity_integration.py`, `tests/test_snapshot_analyse_verwijderen_integration.py`, `tests/test_snapshot_http_integration.py`, `tests/test_waarneming_integration.py`
- Testdienst hergebruikt van item #7765 (basis `b506e227d6c5`): `tests/test_onderbouwing_integration.py`
- Opdracht `sh scripts/check.sh b506e227d6c5023eb6f3996806528e9ee5be93ee`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `fe74405b4c06`, spec `b021b255ecf6`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py tests/test_activiteit.py tests/test_boekjaren_integration.py tests/test_document_delete_integration.py tests/test_document_text_integration.py tests/test_document_ur…`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `fe74405b4c06`, spec `b021b255ecf6`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Hoofdbranch `0da3e37f49a6` samengevoegd vóór de review: merge `b506e227d6c5`
- Controles op het samengevoegde resultaat (item #7765): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `d19855b0bcc3`, spec `b021b255ecf6`, bevindingen: 2
  - hoog: De Ahold-proef slaat de meetrun op voordat regel 808 vereist dat Ahold nog geen analyse heeft, waardoor de proef afbreekt voordat zij de kwaliteitsmaatstaven en een gereed advies op dezelfde eerste analyse kan verifiëren.
  - hoog: Bij herhaling van een opgeslagen run met rekenversie 22 en contractversie 3.0 leverde de startversie nul verschillen op, terwijl de reparatie bij dezelfde invoer vier verschillen op de nieuwe kwaliteitsvelden meldt en de CLI daardoor exitcode 1 geeft.
  - Tegelijk met de controles (item #7765): controles green in 84 s, review in 152 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `fe74405b4c06`, spec `b021b255ecf6`, bevindingen: 1
  - hoog: De reparatie omzeilt de eerdere afbreking door de Ahold-controle naar een variant te verplaatsen, maar de proef moet de kwaliteitsmaatstaven en het gerede advies op dezelfde run uit Eerste analyse met kasbasis toetsen: die stap doet alleen een GET, waarna het adviesscript een ouderrun en een varian…
  - Tegelijk met de controles (item #7772): controles green in 88 s, review in 89 s

#### Acceptatieproeven

- Versie `41651c9f7446`: AKKOORD

#### Eigenaarsbesluiten

- 2026-12-10 00:01:31: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
