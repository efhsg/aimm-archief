# Verslag run 118 — F2.9 bevestiging: contract

De kern van deze spec staat al op `main` sinds run 116 (`382729f`, herstelronde R4-F1):
`SourceListings`, `ConfirmationState`, `CombinationKey` in `evidence/contracts.py`,
`Evidence.confirmation`, het lezen van bronwaarden in Evidence, `_source_listings` in
Application, het importcontract en de documentatie. Deze run voegt de twee open
integratietests toe (Meetbare acceptatie 5 en 7). Productiecode, migraties, frontend en
`scripts/verify-f2.9-live.sh` zijn niet gewijzigd.

## Wijzigingen

- `backend/tests/test_kalender_integration.py`:
  `test_twee_noteringen_elk_met_een_bron_geven_beide_bronwaarden_in_het_snapshot`
  (acceptatie 5). ESEF-identifier op de ene notering, EODHD op de andere. De bevestiging
  toont beide bronnen en geen ontbrekende bron; het snapshot bewaart `netto_omzet` als
  `bevestigd` met `("esef", "25", "25 ifrs-full:Revenue …")` en
  `("eodhd", <leverings-ID van de import>, "Financials.Income_Statement.yearly.2025-12-31.totalRevenue")`.
  Nul requests na de import.
- `backend/tests/test_waarneming_integration.py`:
  `test_ambigue_eodhd_bron_weigert_alleen_een_correctie_zonder_request` (acceptatie 7). Twee
  geldige EODHD-identifiers, kalender en actief document: zonder `--corrigeert` exit 0 en de
  waarneming wordt teruggelezen; met `--corrigeert eodhd` exit 1 met
  `heeft 2 geldige eodhd-identifiers; verwacht precies één`, en de tellingen blijven gelijk.
  Nul requests.

Bestaande tests zijn niet gewijzigd (alleen toevoegingen en één import).

## Controles

| Acceptatie | Commando | Exit | Beslissende uitvoer |
|---|---|---|---|
| 1 (deel) | `uv run --locked ruff format tests/`, `ruff check tests/`, `mypy` | 0 | `All checks passed!`; `Success: no issues found in 81 source files` |
| 2 | de drie `grep`s uit de spec op `backend/src/aimm/application` | 1 (elk) | geen uitvoer |
| 3 | `uv run --locked lint-imports` | 0 | `Application gebruikt alleen de voordeur van Evidence KEPT`; `Contracts: 7 kept, 0 broken.` |
| 3 (proef, teruggezet) | `import aimm.evidence.completeness` in `use_cases.py`, `lint-imports` | 1 | `Application gebruikt alleen de voordeur van Evidence BROKEN`; `aimm.application.use_cases -> aimm.evidence.completeness (l.11)` |
| 4, 5, 7, 8 | `docker compose run --build --rm test pytest -m integration tests/test_kalender_integration.py tests/test_waarneming_integration.py tests/test_keuze_snapshot_integration.py tests/test_bevestiging.py tests/test_snapshot.py tests/test_bevestiging_http_integration.py -q` | 0 | `30 passed, 23 deselected` |
| 5, 7 (mutatie, teruggezet) | EODHD leest van de ESEF-notering, en noteringen ook zonder correctie; dezelfde twee tests | 1 | beide nieuwe tests `FAILED` |
| 6, 9 | `git diff main...HEAD -- backend/src frontend backend/migrations scripts/verify-f2.9-live.sh` | 0 | leeg |
| Selectie | `sh scripts/verify-select.sh` | 0 | `sh scripts/check.sh`, `docker compose run --build --rm test` (draait de server) |

Acceptatie 6 is op deze branch triviaal: `completeness.py` en `evidence/adapters/postgres.py`
wijzigen hier niet. De verhuizing van `CombinationKey` zat in run 116.

## Open punten

- `sh scripts/check.sh` en de volledige integratiesuite zijn niet door de bouwer gedraaid;
  die draait de server (`.ai/loop.json`).
- De Acceptatietest eigenaar (`verify-f2.9-live.sh`) vraagt `EODHD_API_KEY` en een betaalde
  request en is niet gedraaid.
- Zelfcontrole: 1 punt hersteld (Correct: de controle op een ontbrekende bron matchte eerst
  ook de filingcontrole "kostprijs ontbreekt"; nu op "geen geldige").
