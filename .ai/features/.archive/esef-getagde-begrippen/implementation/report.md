# Verslag bouw: ESEF-getagde begrippen

Spec `.ai/features/.archive/esef-getagde-begrippen/spec.md` (SHA-256 `d46e5e3a…`), bouwcommit `8a66c7d`.

## Wijzigingen

- `backend/src/aimm/evidence/catalog.py`: `CATALOG_VERSION` 5 → 6. `leaserente` vervangt
  `rentelasten_splitsing`; `opname_schuld` en `aflossing_schuld` vervangen
  `opname_aflossing_schuld_bruto`, op dezelfde plek. Alle drie EUR, `_P`, bron D, O,
  niet-negatief; de definities noemen last, ontvangen kas en betaalde kas, en sluiten de netto
  mutatie van kortlopende schuld uit. Docstring bijgewerkt.
- `backend/src/aimm/evidence/contracts.py`: `REPORT_NORMALIZATION_VERSION` 1 → 2.
- `backend/src/aimm/evidence/normalization.py`: `IFRS_ESEF` mapt
  `ProfitLossFromDiscontinuedOperations`, `InterestExpenseOnLeaseLiabilities`,
  `ProceedsFromBorrowingsClassifiedAsFinancingActivities` en
  `RepaymentsOfBorrowingsClassifiedAsFinancingActivities`; `rentelasten_totaal` blijft de som.
  Toelichtingen bij beide tabellen bijgewerkt (netto mutatie kortlopende schuld niet gemapt).
- `frontend/src/components/dossier-overview.tsx`: "Leaserente", "Opname van schuld",
  "Aflossing van schuld".
- `project/aimm_canonical_validatie.md` §2: de twee samengestelde rijen gesplitst in één rij per
  begrip.
- `scripts/verify-esef-live.sh`: normalisatieversie 2, 23 begrippen voor 2025-12-28, de vier
  waarden voor 2025 en 2024 en `rentelasten_totaal` 815; `resultaat_beeindigde_activiteiten`
  nul in beide jaren.
- Tests:
  - `test_esef_normalization.py`: de vier tags in de volledige rapportage (23 waarnemingen,
    leaserente los uit hetzelfde feit), netto mutatie kortlopende schuld geeft niets, expliciete
    0 geeft een nulwaarneming en nil niets, foutgevallen bij `InterestExpenseOnLeaseLiabilities`
    (criteria 1, 2, 7).
  - `test_esef_import_integration.py`: filing onder versie 1, daarna force → `unchanged` met de
    vier waarden, tweede force zonder dubbelen, zonder force overgeslagen (criterium 6).
  - `test_esef_leidend_integration.py`: leaserente alleen uit ESEF is `leidend`, nieuw snapshot
    met catalogusversie 6; een snapshot met versie 5 en `rentelasten_splitsing` blijft
    ongewijzigd (criteria 4, 5).
  - `test_waarneming_integration.py`: beide vervallen sleutels geweigerd als onbekend begrip
    (criterium 3).
  - `test_keuze_snapshot_integration.py`: verwachte catalogusversie 5 → 6.

Geen migratie en geen nieuwe dependency.

## Controles

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Selectie | `sh scripts/verify-select.sh` | 0 | `check.sh`, `test`, `verify-f2.6.sh`, `verify-browser.sh` |
| Lint, format, typen | `uv run --locked ruff format --check .`, `ruff check .`, `mypy` (backend) | 0 | `All checks passed!`, `Success: no issues found in 102 source files` |
| Unittests | `uv run --locked pytest -q -m "not integration"` | 0 | `329 passed, 154 deselected` |
| Gerichte integratietests | `docker compose run --build --rm test pytest -m integration -p no:cacheprovider tests/test_esef_import_integration.py tests/test_esef_leidend_integration.py tests/test_keuze_snapshot_integration.py tests/test_waarneming_integration.py` | 0 | `31 passed in 66.76s` |
| F2.6 | `sh scripts/verify-f2.6.sh` op `8a66c7d` | 0 | `F2.6 VERIFICATIE GESLAAGD`, `artifacts/verify-f2.6-20261115T175257Z.log` |
| Browser, run 1 | `sh scripts/verify-browser.sh` op `8a66c7d`, tegelijk met F2.6 en de integratietests | 1 | `Test timeout of 60000ms exceeded` bij `overview.ts:315` |
| Browser, run 2 | idem, alleen | 1 | `Test timeout of 60000ms exceeded` bij `overview.ts:409` |
| Browser op `main` | idem op `200a3af` (tijdelijk uitgecheckt) | 0 | `✓ … (56.1s)`, `BROWSER VERIFICATIE GESLAAGD` |
| Browser, run 3 | idem op `8a66c7d` | 0 | `✓ … (55.7s)`, `1 passed (58.5s)`, `Bronversie 8a66c7d…, werkboom schoon`, `BROWSER VERIFICATIE GESLAAGD`, `artifacts/verify-browser-20261115T180221Z.log` |

De browserfouten waren een overschreden totale testtijd, geen fout in een controle: elke run
kwam verder, en `main` zelf had 56,1 van de 60 seconden nodig (load op de host ongeveer 9,7).
De smoketest gebruikt een nagebootste API voor deze stappen; de wijziging raakt alleen twee
labels. Open punt, buiten deze spec: de smoketest zit op een belaste host op de grens van zijn
limiet van 60 seconden.

`check.sh` en de volledige integratiesuite (`test`) zijn als bouwer in de lus niet gedraaid; de
server draait ze. `verify-esef-live.sh` (acceptatietest eigenaar) is niet gedraaid.

Zelfcontrole: 1 punt hersteld (Compleet: `catalogusversie 5` in
`test_keuze_snapshot_integration.py`).

<!-- promptmanager-loop-run-trace run=152 -->
## Runspoor looprun #152

Dit runspoor vat het opgeslagen bewijs van looprun #152 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 152
- Keten: `Implementation loop`
- Branch: `delivery/run-152-esef-getagde-begrippen` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `17b15b81b54e`, spec `d46e5e3aafc2`

### Release

- Releasecommit: `b17fbee0c922`
- Mergecommit: `14c0328ba61b`
- Gedeployde commit: `14c0328ba61b`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `17b15b81b54e`, spec `d46e5e3aafc2`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `17b15b81b54e`, spec `d46e5e3aafc2`
- Eerdere controlerondes: 0

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `17b15b81b54e`, spec `d46e5e3aafc2`, bevindingen: geen bevindingen

### Acceptatieproeven

- Versie `b17fbee0c922`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-15 19:23:04: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
