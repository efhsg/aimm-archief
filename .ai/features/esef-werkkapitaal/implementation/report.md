# Mutatie werkkapitaal uit ESEF — Uitvoering

Bouw van [spec.md](../spec.md) op branch `delivery/run-162-esef-werkkapitaal`, 16 november 2026.
Verify-scripts draaiden in eigen wegwerpprojecten, nooit tegen `aimm-dev`.

## Commits

- `a437e50` ADD: Mutatie werkkapitaal uit ESEF als verschil van twee tags.

## Wat er veranderde

- `normalization.py`: de combinatie `verschil` (eerste concept min tweede). Ze levert alleen
  een waarde als beide concepten voor dezelfde periode en in dezelfde valuta getagd zijn,
  anders niets. Het bronpad is `<concept 1> <periode> - <concept 2> <periode>`.
- `IFRS_ESEF`: `mutatie_werkkapitaal` = `CashFlowsFromUsedInOperations` −
  `CashFlowsFromUsedInOperationsBeforeChangesInWorkingCapital`, als stroom. De regel
  "alleen de onderdelen zijn getagd" is uit de toelichting weg.
- `completeness.source_rounding`: splitst een bronpad op ` + ` en ` - `, zodat de afronding
  van een verschil de som is van de halve afrondingseenheden van beide feiten.
- `REPORT_NORMALIZATION_VERSION` 3 → 4. Twee integratietests vergelijken nu met de constante
  in plaats van de letterlijke 3.
- `verify-f2.9-live.sh`: verwacht `REGEL|mutatie_werkkapitaal|2025-Q1..Q4|leidend|ja`.
- Geen migratie en geen nieuwe dependency.

## Tests

- `test_esef_normalization.py`: Meetbare acceptatie 1 en 2 (163 en −10 mln; geen waarde bij
  één concept of bij twee valuta).
- `test_kwartalen_automatisch.py`: Meetbare acceptatie 3 (jaar `leidend` met EODHD-melding,
  vier kwartalen `leidend`, afronding van het verschil 1 mln).

## Bewijs

| Commando | Exit | Log |
|---|---|---|
| `uv run pytest -q tests/test_esef_normalization.py tests/test_kwartalen_automatisch.py tests/test_esef_leidend.py tests/test_nulkwartalen.py tests/test_evidence_normalization.py` (in `backend/`) | 0, 119 passed | — |
| `docker compose run --build --rm test pytest -m integration -p no:cacheprovider tests/test_esef_import_integration.py -q` | 0, 10 passed | `artifacts/esef-import-integration.log` |
| `sh scripts/verify-f2.6.sh` (selectie van `verify-select.sh`) op `a437e50` | 0, "F2.6 VERIFICATIE GESLAAGD" | `artifacts/verify-f2.6-20261116T121159Z.log` |

Niet gedraaid: `check.sh` en de volledige integratiesuite (die draait de server), en
`verify-f2.9-live.sh` (betaalde request; hoort bij de acceptatiefase).

Zelfcontrole: geen.

## Herstelronde 1

Start op `957f81b`.

- `tests/test_kwartalen_automatisch.py`: `ruff format` toegepast; de rode formatcontrole in
  `check.sh` is daarmee weg.
- `normalization.py` (R1-F1): de toelichting over immateriële activa staat nu boven de
  `capex_totaal`-mapping, waar ze bij hoort.

| Commando | Exit | Log |
|---|---|---|
| `uv run ruff format --check` op beide bestanden (in `backend/`) | 0 | — |
| `sh scripts/verify-f2.6.sh` (selectie `verify-select.sh 957f81b`) op `6b0de94` | 0, "F2.6 VERIFICATIE GESLAAGD" | `artifacts/verify-f2.6-20261116T121517Z.log` |

Zelfcontrole: geen.
