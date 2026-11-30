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
