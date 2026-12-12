# Analyse opnieuw opstellen en volgmoment na de opening

**Status:** open
**Methode met bron:** Geen rekenwerk. Het volgmoment is het eerste periodebericht na de cijfers waarop de analyse
rust (point-in-time). Het bestaande mechanisme met publicatietermijnen blijft staan.
**Doel:** Erwin bepaalt zelf wanneer de agent een nieuwe analyse opstelt, ook als er al analyses zijn. Het volgmoment
noemt het eerste bericht dat de analyse nog niet kent.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) (geen knellende poorten),
[codestandaard](../../../../.claude/rules/coding-standards.md), [testing.md](../../../../.claude/rules/testing.md) en
[ui.md](../../../../.claude/rules/ui.md). Hergebruik `start_met_peildatum`, `NoAnalysis` en `_volgmoment`. Geen nieuw
begrip, geen nieuwe bron. Ontwerp: [design.md](design.md).
**Vastgelegd:** 12 december 2026, [controle Lululemon ronde 4, M1](../../../../artifacts/controle/LULU-2026-12-12/verslag-ronde4.md)
(lokaal) en Erwins melding van dezelfde dag.

## Symptoom

- **Analysepoort.** Na de deploy van run 509 wilde Erwin voor Lululemon een verse analyse op het nieuwe snapshot.
  "Eerste analyse opstellen" bestaat alleen zolang het aandeel geen analyse heeft. Hij moest alle analyses en
  snapshots verwijderen om de agent opnieuw te laten opstellen.
- **Volgmoment.** Analyse nr. 1 van Lululemon (`08e9bf6b`, snapshot `9ab3907d`) opent op 1 november 2026 uit het
  10-Q over Q3, maar het volgmoment noemt "2026-Q3-bericht · uiterlijk 31 dec 2026": het bericht waarop de analyse al
  rust. Bij Ahold (opening 30 september, koersdatum 8 december) klopt het wel: "2026-Q4-bericht".

## Oorzaak

- `start_met_peildatum` (`application/eerste_analyse.py:156-157`) weigert zonder vertrekpunt met "Dit aandeel heeft
  al een analyse"; de afronding (`:524-526`) weigert hetzelfde. De UI toont de knop alleen in `NoAnalysis`
  (`frontend/src/components/security-analyses.tsx:2101-2109`). De andere routes houden de aannames van een oudere
  analyse vast: "Nieuwe analyse" kopieert ze, "Aannames laten herzien" wijzigt alleen bij een nieuw feit.
- `_volgmoment` (`application/rapport_schema.py:1560`) kiest de vroegste periode waarvan de publicatietermijn
  (kwartaal +60, boekjaar +120 dagen) na de koersdatum ligt. Het kijkt niet naar de openingsdatum van de run. Q3 van
  Lululemon eindigt op 1 november; de termijn loopt tot 31 december, na de koersdatum van 11 december.

## Gewenst gedrag

1. **Analyse opnieuw opstellen.** Met analyses aanwezig kan Erwin de agent een nieuwe analyse laten opstellen op het
   nieuwste snapshot, zonder vertrekpunt, zoals de eerste. Eerdere analyses en snapshots blijven staan; niets wordt
   verwijderd of overschreven. Geeft dezelfde invoer een bestaande analyse, dan opent die met de bestaande melding
   "Geen nieuwe analyse: nr. … heeft dezelfde invoer en rekenversie". De twee weigeringen vervallen.
2. **Volgmoment na de opening.** `_volgmoment` slaat elke periode over die eindigt op of vóór de openingsdatum van
   de run (`openingsdatum.datum`; zonder kwartaalopening het boekjaareinde). Verder blijft de keuze gelijk.
3. **Wat Erwin daarna ziet:**
   - in het tabblad Analyse naast "Nieuwe analyse" en "Aannames laten herzien" de knop "Analyse opnieuw opstellen"
     (zie [design.md](design.md));
   - bij Lululemon nr. 1 als volgmoment "2026-Q4-bericht · uiterlijk 1 apr 2027" (Q4 eindigt 31 januari 2027).

## Acceptatie

- Tests, door bestaande tests in `test_eerste_analyse.py` en de tests van het rapportschema aan te passen of aan te
  vullen, per regel één normaal en één faalgeval:
  - **Regel 1:** een start zonder vertrekpunt bij een aandeel met een analyse maakt een opdracht op het nieuwste
    snapshot en een nieuwe run. Zonder snapshot blijft "Maak eerst een snapshot".
  - **Regel 2:** een run met opening 1 november 2026 en koersdatum 11 december 2026 (kalender Lululemon) geeft
    "2026-Q4-bericht · uiterlijk 1 apr 2027". Een run met opening op het boekjaareinde 1 februari 2026 en dezelfde
    koersdatum geeft het eerste bericht na 1 februari waarvan de termijn nog loopt, zoals nu.
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- **Eigenaar, na de deploy op aimm-dev:** Lululemon → Analyse toont "Analyse opnieuw opstellen". Het rapport en de
  analyse van nr. 1 tonen het Q4-volgmoment. Geen live-proef: beide regels zijn deterministisch en de acceptatie-
  omgeving heeft geen agentlogin.

## Beschermde invarianten

- Bestaande analyses, snapshots en aanbevelingen veranderen niet.
- "Nieuwe analyse" en "Aannames laten herzien" werken als nu.
- Een start terwijl een opdracht loopt, gedraagt zich als nu.

## Buiten deze opdracht

- **Een verschenen bericht dat de opening niet draagt** (bijvoorbeeld een kwartaal met onbruikbare balans): het
  volgmoment kan dat bericht noemen. Eerst een geval dat een oordeel verandert.
- **Rapportageritme per bedrijf (halfjaar):** AIMM rekent elk bedrijf per kwartaal. Eerst NN Group als proefgeval.
- **Het rapport-PDF dat weigert bij lange staaflabels** (controle ronde 4, M2): een aparte bugfix.

## Reparatie

**Oorzaak.** Zoals in Oorzaak: twee weigeringen in `eerste_analyse.py` (start en `_bewaar_run`) en een UI-knop alleen
in `NoAnalysis`; `_volgmoment` keek alleen naar de koersdatum.

**Wijziging.**

- `start_met_peildatum`: de controle "Dit aandeel heeft al een analyse" en de helper `_alleen_tussenruns` vervallen.
  Een start zonder vertrekpunt maakt een opdracht op het nieuwste snapshot, zoals de eerste.
- `_bewaar_run`: de tweede weigering vervalt. Geeft Analytics bij gelijke invoer een run van een eerdere opdracht
  terug (`herkomst` niet in `eerste_analyse_id`/`id`), dan rondt `uitvoer` de opdracht af met die run, zonder
  kasbrugherstel en zonder nieuw advies. Bestaande runs en aanbevelingen blijven zo ongewijzigd.
- `_volgmoment` (`rapport_schema.py`): slaat perioden over die eindigen op of vóór `openingsdatum.datum` van de run
  (bij een opening op het boekjaareinde is dat die datum). Zonder openingsdatum blijft de keuze als voorheen.
- Frontend (`security-analyses.tsx`), volgens design.md: knop "Analyse opnieuw opstellen" na "Aannames laten
  herzien", uitlegregel met peildatum, paneel met horizon en normen (Annuleren, Opstellen), voortgangskop
  "Analyse wordt opgesteld", na afloop de bestaande `StatusLine` ("Analyse nr. … gemaakt" of "Geen nieuwe analyse:
  nr. … heeft dezelfde invoer en rekenversie"), bij mislukken een melding in de kaart met "Opnieuw proberen". De
  melding over een nieuwer snapshot noemt beide routes.

**Bewijs.**

- `test_eerste_analyse.py::test_analyse_opnieuw_opstellen_naast_bestaande_analyse`: tweede start na een analyse
  geeft een opdracht op het nieuwste snapshot en een tweede run, de eerste blijft; gelijke invoer opent de bestaande
  run zonder advies; zonder snapshot blijft "Maak eerst een snapshot". Faalt zonder de wijziging.
- `test_rapport.py::test_volgmoment_noemt_eerste_bericht_na_de_opening`: kalender Lululemon, koersdatum 11 december
  2026; opening 1 november 2026 geeft "2026-Q4-bericht · uiterlijk 1 apr 2027" (faalde zonder de wijziging met het
  Q3-bericht), opening 1 februari 2026 geeft ongewijzigd "2026-Q3-bericht · uiterlijk 31 dec 2026".
- `test_eerste_analyse_integration.py`: vier asserties op de oude weigering (422) vervallen; in
  `test_api_toegang_opslag_en_herstel` bewijst een tweede start met gelijke invoer dat de bestaande run opent, met
  één adviestaak en één run.
- Waargenomen: `sh scripts/check.sh main` exit 0 ("LAAG 1 GESLAAGD"); de integratietests uit
  `sh scripts/verify-select.sh main` (26 tests) exit 0.

### Herstel R1-F1

**Geschonden regel.** Gewenst gedrag 1: geeft dezelfde invoer een bestaande analyse, dan opent die. Na een eigen
tussenrun (poging 1, herstel nodig) koos `uitvoer` met `max()` de nieuwere tussenrun boven de bestaande analyse die
poging 2 teruggaf, en rondde die tussenrun zonder advies af.

**Wijziging.** `eerste_analyse.py`: bij `bestaand` vergelijkt `uitvoer` niet meer met de tussenrun; de opdracht
rondt af met de bestaande run. De tussenrun blijft bewaard (er verdwijnt niets).

**Bewijs.** `test_eerste_analyse.py::test_opnieuw_opstellen_opent_bestaande_analyse_na_eigen_tussenrun`: na een
analyse geeft een nieuwe opdracht in poging 1 een geblokkeerde tussenrun en in poging 2 de invoer van de bestaande
run; de opdracht is gereed met `run_id` van de bestaande run, zonder advies. Faalt zonder de wijziging (waargenomen).
`ruff`, `mypy` en `pytest tests/test_eerste_analyse.py` (67 passed) slagen.

<!-- promptmanager-loop-run-trace run=513 -->
### Runspoor looprun #513

Dit runspoor vat het opgeslagen bewijs van looprun #513 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 513
- Keten: `Bugfix`
- Branch: `delivery/run-513-analyse-opnieuw-en-volgmoment` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `24c8c0fdecc1`, spec `75dac1edbb2f`

#### Release

- Releasecommit: `096da7dd474b`
- Mergecommit: `02056d2efa17`
- Gedeployde commit: `02056d2efa17`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `tests/test_eerste_analyse_integration.py`, `tests/test_market_integration.py`, `tests/test_marktgegevens_integration.py`, `tests/test_opening_peildatum.py`
- Testdienst hergebruikt van item #8952 (basis `0031426d33d0`): `tests/test_overzicht_integration.py`
- Opdracht `sh scripts/check.sh 0031426d33d0eb91f5956c4487fd4d4cf41f6730`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `24c8c0fdecc1`, spec `75dac1edbb2f`
- Opdracht `docker compose run --build --rm test pytest -m integration -n auto -p no:cacheprovider tests/test_eerste_analyse_integration.py tests/test_market_integration.py tests/test_marktgegevens_integration.py tests/test_opening_peildatum.py`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `24c8c0fdecc1`, spec `75dac1edbb2f`
- Eerdere controlerondes: 1

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 7, gecontroleerde versie inhoud `bff99d0e99a4`, spec `75dac1edbb2f`, bevindingen: 2
  - hoog: Als de agent na een nieuwe tussenrun met een afwijkende kasbrug zijn aannames corrigeert naar die van een bestaande analyse, kiest max() de recentere tussenrun en rondt \_afronden die zonder advies af, waardoor Erwin de ongecorrigeerde analyse opent en de melding over gelijke invoer mist in plaats v…
  - middel: Bij herladen van het tabblad tijdens opnieuw opstellen verdwijnen restartRuns en restarting terwijl de opdracht doorloopt, waardoor Erwin de kop voor aannames herzien ziet en na afloop de vereiste resultaatmelding of bij mislukking de knop Opnieuw proberen mist.
  - Tegelijk met de controles (item #8952): controles green in 51 s, review in 38 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 10, gecontroleerde versie inhoud `24c8c0fdecc1`, spec `75dac1edbb2f`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #8960): controles green in 43 s, review in 20 s

#### Acceptatieproeven

- Versie `096da7dd474b`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-12 22:23:11: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
