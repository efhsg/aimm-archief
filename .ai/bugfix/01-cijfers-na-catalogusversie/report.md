# Een nieuw catalogusbegrip wordt nooit uit bestaande documenten gelezen

**Status:** open
**Vastgelegd:** 29 november 2026 (melding Erwin: ‘Betaalde rente buiten CFO’ ontbreekt bij Ahold, boekjaar 2025)
**Herkomst:** aimm-dev, alleen gelezen: `evidence.figure_runs` en `aimm bevestiging` voor Ahold. Het gat is daarna
door de agent als analistinvoer gevuld (2021–2025).
**Git-basis bij onderzoek:** `80a8a2a`
**Spec:** [Documentcijfers](../../features/.archive/documentcijfers/spec.md)

## Symptoom

`betaalde_rente_buiten_cfo` kwam in catalogusversie 14 (kasbrug-kruistoets). Bij Ahold bleef het begrip voor elk
boekjaar ‘ontbrekend’. De waarde stond wel in documenten die al in AIMM zaten: ‘Interest paid’ in het Q4
2025-rapport, het Q4 2023-rapport en de jaarverslagen 2021 en 2024. Op aimm-dev draaiden alle figure-runs onder
catalogusversie 11 of zonder versie (17 en 18 november). Elk later toegevoegd begrip ontbreekt dus bij elk aandeel,
totdat iemand het met de hand aanvult.

## Oorzaak

Een figure-run vraagt alleen de begrippen die op dat moment open staan
(`open_requirements`, `backend/src/aimm/evidence/api.py` regel 2498). Hij start alleen bij het toevoegen van een
document of via **Alle cijfers opnieuw lezen**. Een hogere `CATALOG_VERSION` start niets.

## Gewenst gedrag

- Een document is verouderd als het actief is, het brontype `jaarverslag` of `kwartaalbericht` heeft en geen
  figure-run met status ‘gereed’ onder de huidige `CATALOG_VERSION`.
- `aimm cijfers bijwerken` start voor elk aandeel een figure-run voor elk verouderd document. De runs lopen na elkaar,
  met de bestaande `run_figure_run`. Ze geven bestaande waarden opnieuw volgens `outdated_figures` en de herleveringen.
  De opdracht meldt per aandeel het aantal gestarte runs. Zonder `AIMM_AI_PROVIDER` start ze niets en meldt ze dat.
- `scripts/release.sh` start na een geslaagde deploy `aimm cijfers bijwerken` op de achtergrond in de api-container
  en wacht er niet op. Alleen de release van aimm-dev leest dus automatisch opnieuw. Tests en acceptatieomgevingen
  starten niets.
- Een mislukte run blijft zoals nu ‘mislukt’ bij het document. De volgende release of opdracht probeert dat document
  opnieuw.
- Geen migratie, geen nieuw HTTP-pad, geen wijziging aan de figure-run zelf.

## Acceptatie

- **Eenheidstest** van de selectie, met per regel een normaal en een faalgeval:
  - ‘gereed’ onder een oudere versie of zonder run telt als verouderd;
  - ‘gereed’ onder de huidige versie telt niet;
  - ‘mislukt’ onder de huidige versie telt als verouderd;
  - ingetrokken documenten en andere brontypen tellen niet.
- **Integratietest:** `aimm cijfers bijwerken` start met een testlezer alleen runs voor de verouderde documenten,
  na elkaar. Zonder `AIMM_AI_PROVIDER` start ze niets.
- `sh scripts/check.sh` slaagt.

Na `/merge-deploy` ziet Erwin in **Documenten** van Ahold bij elk jaarverslag en kwartaalbericht een figure-run van
de releasedag.

## Reparatie

**Oorzaak.** Een figure-run startte alleen bij een nieuw document of via **Alle cijfers
opnieuw lezen**. Niets keek na een hogere `CATALOG_VERSION` welke documenten nog niet onder
die versie gelezen waren.

**Wijziging.**

- `outdated_figure_documents` (`evidence/api.py`) is de pure selectie: actief, `jaarverslag`
  of `kwartaalbericht`, en geen run op ‘gereed’ onder de huidige `CATALOG_VERSION`. De
  adapter levert per run document, status en versie (`figure_run_versions`).
- `Evidence.start_outdated_figure_runs` start per aandeel in één transactie een run voor elk
  verouderd document, onder de exclusieve documentlock, zoals `start_all_figure_runs`.
- `aimm cijfers bijwerken` (`application/cli.py`) loopt alle aandelen langs, meldt per
  aandeel het aantal gestarte runs en draait ze na elkaar met de bestaande `run_figure_run`.
  Zonder `AIMM_AI_PROVIDER` meldt ze dat en start ze niets. De opdracht laadt de AI-instellingen
  zoals de API.
- `scripts/release.sh` start na een geslaagde deploy `docker compose … exec -d api aimm
  cijfers bijwerken` en wacht er niet op. Lukt de start niet, dan meldt het log dat; de
  release blijft geslaagd. Bij ‘al gedeployd’ start niets.
- Geen migratie, geen HTTP-pad en geen wijziging aan de figure-run zelf.

### Controles

- Eenheidstests `-k bugfix01` in `tests/test_documentcijfers.py`: 5 geslaagd (gereed oud,
  zonder versie, huidig, mislukt huidig, zonder run; ingetrokken en andere brontypen).
- `ruff format`, `ruff check` en `mypy` in `backend/`: geslaagd.
- Integratietest in de `test`-dienst (`-k "bugfix01 or lease_definitie_ma3"`, serieel): 2
  geslaagd. Zonder `AIMM_AI_PROVIDER` geen modelbeurt. Met een testlezer alleen de twee
  documenten onder de oude versie, elk ‘gereed’; het document onder de huidige versie houdt
  zijn run; een tweede aanroep start niets.
- Selector: `check.sh`, integratiesuite, `verify-release` en `verify-f2.6`. Op een tijdelijke
  commit (daarna teruggezet): `sh scripts/verify-release.sh` exit 0
  (`artifacts/verify-release-20261130T094238Z.log`; elke deploy-release logt de
  achtergrondstart met exit 0) en `sh scripts/verify-f2.6.sh` exit 0
  (`artifacts/verify-f2.6-20261130T094417Z.log`). `check.sh` en de volledige
  integratiesuite heb ik niet gedraaid; die draait de server.

### Herstel R1-F1, R1-F2 en R1-F3

**R1-F1 — alleen aimm-dev leest automatisch opnieuw.** `scripts/release.sh` startte
`aimm cijfers bijwerken` in elk project. Het script start de opdracht nu alleen als
`COMPOSE_PROJECT_NAME` in `.env` `aimm-dev` is; anders logt het
`Cijfers bijwerken overgeslagen: project <naam> is niet aimm-dev`. `scripts/verify-release.sh`
controleert na de geslaagde deploy-release dat het wegwerpproject die regel logt en geen
`exec -d api aimm cijfers bijwerken` start.

**R1-F2 — de lock beslist op de actuele runs.** `Evidence.start_outdated_figure_runs` toetste
onder de documentlock opnieuw met de runs van vóór de lock. Het leest ze nu onder de lock
opnieuw (`figure_run_versions`). `record_figure_run` zet ‘gereed’ onder dezelfde exclusieve
lock, dus een run die intussen klaar is, telt mee en er start niets.

**R1-F3 — afgebroken runs van de opdracht worden `mislukt`.** `FigureRunRecovery` leeft per
proces; de API sluit afgebroken runs af bij het volgende verzoek, de CLI eindigde met de
registratie in haar geheugen. `update_figures` (`application/cli.py`) werkt nu zoals de
bulkherlezing van de API: een run die niet vast te leggen is, wordt gemeld en de volgende run
gaat door (die faalt bij een onbereikbare database ook en wordt geregistreerd). Na de lus, ook
bij een fout bij het starten, sluit `_close_abandoned_figure_runs` de geregistreerde runs af
met `recover`; bij een `OperationalError` probeert het na 10 seconden opnieuw, tot het lukt.
De opdracht eindigt dan met exit 1. Runs van de API raakt dit niet: de CLI roept
`recovery.start` niet aan.

**Controles.**

- Nieuwe integratietests in `tests/test_documentcijfers_integration.py`:
  `test_bugfix01_cijfers_bijwerken_beslist_onder_de_documentlock` (selectie ziet geen
  geslaagde run, onder de lock wel: geen run gestart) en
  `test_bugfix01_cijfers_bijwerken_sluit_afgebroken_runs_af_na_databaseherstel` (database
  valt weg na de modelbeurt van de eerste run; één pauze, daarna staan beide runs onder de
  nieuwe versie op `mislukt`, exit 1, één modelvraag).
- `docker compose run --rm test pytest tests/test_documentcijfers_integration.py
  tests/test_documentcijfers.py -k "bugfix01 or lease_definitie_herstelt or
  lease_definitie_alle_cijfers" -n 0`: 10 geslaagd. Met `api.py` en `cli.py` van `e792bd5`
  falen beide nieuwe tests (2 failed, 1 passed).
- `ruff format --check`, `ruff check` en `mypy` in `backend/`: geslaagd.
- Selector (`verify-select.sh HEAD`): `check.sh`, integratiesuite, `verify-release` en
  `verify-f2.6`. Op een tijdelijke commit (daarna teruggezet): `sh scripts/verify-release.sh`
  exit 0 (`artifacts/verify-release-20261130T095422Z.log`; beide deploy-releases loggen
  ‘Cijfers bijwerken overgeslagen’) en `sh scripts/verify-f2.6.sh` exit 0
  (`artifacts/verify-f2.6-20261130T095602Z.log`). `check.sh` en de volledige integratiesuite
  heb ik niet gedraaid; die draait de server.
