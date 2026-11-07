# F2.7 catalogus — Uitvoering (run 103)

**Spec:** [spec.md](../spec.md), SHA-256 `a19d935d…e8da8`, broncommit `017ad41`.
**Branch:** `delivery/run-103-f2-7-catalogus-lease`. Geen review, merge of release in deze run.

## Resultaat

- `catalog.py`: `CATALOG_VERSION` 2 → 3. Nieuw begrip `leasebetalingen` (EUR, `_P`,
  bron `D`, `V`) direct vóór `leaseaflossingen`. `leaseaflossingen` krijgt de
  definitie "Aflossing van leaseverplichtingen, alleen hoofdsom (IFRS 16)", `V*` en
  berekening "Berekeningen met afzonderlijke leasehoofdsom"; bron blijft `E→D`. De
  moduledocstring noemt als reden het afgewezen leveranciersaggregaat (§3,
  jaarverslagaansluiting 7 november); "tot de jaarverslagaansluiting" is vervallen.
- `test_evidence_volledigheid.py`: docstring van
  `test_volledigheid_leaseaflossingen_vragen_documentbevestiging` met dezelfde reden;
  geteste gedrag ongewijzigd. Nieuwe test
  `test_volledigheid_leasebetalingen_zijn_v_en_leasehoofdsom_v_ster` met de twee
  voorgeschreven uitkomsten.
- `backend/pyproject.toml`: alleen `aimm.evidence.catalog` en
  `aimm.evidence.completeness` toegevoegd aan `source_modules` van "Publieke contracten
  en operaties importeren geen infrastructuur". De runner weigerde de wijziging niet.
- Niet gewijzigd: `completeness.py`, `contracts.py`, migraties, API, frontend.

## Bewijs

| Controle | Commando | Exit | Relevante uitvoer | Log |
|---|---|---|---|---|
| Leasetest vóór catalogus (test-first) | `cd backend && uv run --locked pytest -m "not integration" -q -k leasebetalingen` | 1 | `1 failed` (AssertionError, begrip bestond nog niet) | terminal |
| Importgrens met tijdelijke `import sqlalchemy  # noqa: F401` in `catalog.py` | `cd backend && uv run --locked lint-imports` | 1 | `Publieke contracten en operaties importeren geen infrastructuur BROKEN`; `aimm.evidence.catalog is not allowed to import sqlalchemy:`; `aimm.evidence.catalog -> sqlalchemy (l.27)`; `Contracts: 5 kept, 1 broken.` | `artifacts/f2-7-catalogus-lease/lint-imports-met-sqlalchemy.log` |
| Importgrens zonder de import (verwijderd, niet gecommit) | `cd backend && uv run --locked lint-imports` | 0 | `Publieke contracten en operaties importeren geen infrastructuur KEPT`; `Contracts: 6 kept, 0 broken.` | `artifacts/f2-7-catalogus-lease/lint-imports-zonder.log` |
| Volledigheidstests | `cd backend && uv run --locked pytest -m "not integration" -q -k volledigheid` | 0 | `32 passed` | terminal |
| Laag 1 (werkboom, vóór commit) | `sh scripts/check.sh` | 0 | `112 passed`; `LAAG 1 GESLAAGD` | `artifacts/f2-7-catalogus-lease/check.log` |

De failing run toont ook dat `completeness` via `catalog` geraakt wordt
(`aimm.evidence.completeness -> aimm.evidence.catalog (l.13)`).

Selectie en laag 1 op de eindcommit: zie de eindrapportage van de run; het
verslag maakt deel uit van die commit en kan zijn eigen hash niet noemen.

## Zelfcontrole

Geen punten te herstellen.

- Correct: volledig snapshot zonder `leasebetalingen` → `onvolledig` met alleen dat
  V-begrip; zonder `leaseaflossingen` → `volledig` met alleen de leaseberekening
  geblokkeerd. De bestaande V*-test (`capex_onderhoud_groei`) blijft exact één
  berekening en 13 combinaties tellen.
- Consistent: definitie, perioden, bron en V/V* naast §2 gelegd; afwijking E→D
  beschreven in de docstring.
- Compleet: `grep` op `leaseaflossingen`, `leasebetalingen`, `CATALOG_VERSION` en
  "jaarverslagaansluiting" in `backend` en `frontend/src`: geen andere vindplaatsen.
- YAGNI/KISS: precies één test, geen nieuw contract.

## Beperkingen

- Gegevens in de Markdown-documentatie die nog "catalogusversie 2" noemen, zijn niet
  aangepast; de spec beperkt de wijziging tot catalogus, test, contract en verslag.
- De berekeningsnaam is een plaatshouder tot fase 3 een concrete methode noemt.
- Laag 2 (`docker compose run --build --rm test`) is alleen gedraaid als
  `verify-select.sh` hem selecteert.

## Eigenaaracceptatie — 7 november 2026

Erwin heeft de [acceptatietest](../spec.md#acceptatietest-eigenaar) na de release
(merge `f07c7a8`, live op aimm-dev volgens `artifacts/release-20261107T135908Z.log`)
beoordeeld en **akkoord** bevonden.

| Stap | Uitkomst |
|---|---|
| 1. Leasebegrippen naast canonical-validatie §2 | Definitie, perioden, bron en V/V* gelijk; E→D bij `leaseaflossingen` als bewuste afwijking in de docstring |
| 2. `CATALOG_VERSION` | `3`, exit 0 |
| 3. `pytest -m "not integration" -v -k volledigheid` | `32 passed, 116 deselected`, inclusief `test_volledigheid_leasebetalingen_zijn_v_en_leasehoofdsom_v_ster` |
| 4. `lint-imports` in dit verslag | Met tijdelijke import `BROKEN` (`aimm.evidence.catalog -> sqlalchemy`), zonder `6 kept, 0 broken` |

Stap 2 en 3 zijn op `main` `f07c7a8` gedraaid in de PromptManager-runner
(`docker exec -w /projects/aim/aimm/backend pma_yii …`), zonder database en niet
tegen aimm-dev. Log: `artifacts/f2-7-catalogus-lease-acceptatie-20261107.log`.
De logs van stap 4 staan in de run-worktree onder
`artifacts/f2-7-catalogus-lease/`.
