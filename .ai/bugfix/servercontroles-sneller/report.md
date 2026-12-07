# Servercontroles duren twee minuten

**Status:** open
**Doel:** de servercontroles van een gewone wijziging gebruiken de beschikbare CPU's en duren daardoor ongeveer 75 tot
90 seconden in plaats van ongeveer twee minuten, zonder dat een controle wegvalt.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
Gebruik het bestaande mechanisme van werkerdatabases; er komt geen nieuwe controle bij en er vervalt geen test.
**Vastgelegd:** 7 december 2026, na run 343 (besluit Erwin: "Bugfix servercontroles schrijven"). Specreview 293:
review 1 verwerkt.
**Git-basis bij onderzoek:** `dd5549cd`

## Symptoom

In de runs 341–343 duurden de servercontroles per ronde 97 tot 133 seconden. Run 343, ronde 2: `check.sh` 105 s
(laag 1: 365 tests in 74 s) en de integratiesuite 116 s (101 tests in 99 s, de rest image en database). Beide lopen
tegelijk; de langste bepaalt de duur.

## Oorzaak

Beide suites draaien op vier werkers. Laag 1 met `-n 4` (`scripts/check.sh`), in de runnercontainer van PromptManager
zonder CPU-limiet. De integratiesuite op de Engine `pma-agent`, met vier werkerdatabases `aimm_test_gw0` t/m `gw3`
(`docker/db-init.sh`, `scripts/test-databases.sh`) en daarom vier werkers (`_WORKERS = 4` in
`backend/tests/conftest.py`). Runner en Engine delen dezelfde 14 CPU's en draaien tegelijk; samen gebruiken de suites
er 8.

## Gewenst gedrag

1. **Laag 1 met zes werkers:** `scripts/check.sh` draait `pytest -n 6` op beide plaatsen.
2. **Integratiesuite met acht werkers:** acht werkerdatabases `aimm_test_gw0` t/m `gw7` in `docker/db-init.sh` en
   `scripts/test-databases.sh`, en `_WORKERS = 8` in `backend/tests/conftest.py`. De bestaande terugval blijft: is
   niet elke werkerdatabase bereikbaar, dan draait de suite serieel met de bestaande herstelmelding. Dat geldt voor
   een bestaand volume zonder `gw4`–`gw7`; herstel met `sh scripts/test-databases.sh`. Een nieuwe loop krijgt een vers
   volume met acht databases.
3. **Scripts en teksten gaan mee:** `scripts/verify-1b.sh` en `scripts/verify-test-databases.sh` verwachten acht
   werkerdatabases en acht werkers. Elke andere vermelding van vier werkers of `gw3` (onder meer `compose.yaml`,
   `docker/backend.Dockerfile`, de kop van `docker/db-init.sh`, docstrings in `conftest.py` en
   `backend/tests/test_testdatabases.py`, en `README.md`) gaat mee.

## Acceptatie

- Alle controles die `sh scripts/verify-select.sh main` noemt, slagen; omdat `conftest.py` verandert, is dat de hele
  integratiesuite, plus onder meer `verify-1b` en `verify-test-databases`.
- **Wat Erwin daarna ziet:** in het dashboard van de volgende runs duren de servercontroles van een gewone wijziging
  ongeveer 75 tot 90 seconden, waar het eerder ongeveer twee minuten was. Deze run zelf is daarvoor geen maat, omdat
  hij de hele integratiesuite draait.

## Beschermde invarianten

- Geen test vervalt; de selectie per wijziging (`scripts/relevante-tests.py`) blijft gelijk.
- De projectgrens van de testdatabases (nooit aimm-dev) en hun eigenaar en rechten blijven gelijk.
- Geen productcode verandert.

## Buiten deze opdracht

- Het vaste deel buiten pytest: ongeveer 31 s in `check.sh` (uv, ruff, mypy, import-linter, frontend) en ongeveer
  17 s voor image en database bij elke integratierun. Dat bepaalt of één minuut haalbaar wordt.
- Trage tests in laag 1 (`test_rapport.py` en `test_eerste_analyse.py`, tot 11 s per test). De drie traagste
  rapporttests toetsen naast de opmaak ook bronnummers, de datering van openingsposten of een rapport dat anders
  geweigerd wordt; ze blijven.
