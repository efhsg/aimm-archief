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
