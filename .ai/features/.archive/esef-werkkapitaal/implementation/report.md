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

<!-- promptmanager-loop-run-trace run=162 -->
## Runspoor looprun #162

Dit runspoor vat het opgeslagen bewijs van looprun #162 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

### Run

- Runnummer: 162
- Keten: `Implementation loop`
- Branch: `delivery/run-162-esef-werkkapitaal` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `feefb395fb96`, spec `91dc3a2a3c03`

### Release

- Releasecommit: `ad207b31e341`
- Mergecommit: `4a55e1c44a96`
- Gedeployde commit: `4a55e1c44a96`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `feefb395fb96`, spec `91dc3a2a3c03`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `feefb395fb96`, spec `91dc3a2a3c03`
- Eerdere controlerondes: 1

### Hoofdbranch

- Hoofdbranch `9e9c43a8fa7e` samengevoegd na de acceptatie: merge `ad207b31e341`
- Controles op het samengevoegde resultaat (item #2067): overgenomen van item #2060, de hoofdbranch bracht alleen Markdown

### Reviews

- Reviewronde 1: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 9, gecontroleerde versie inhoud `05c64f3c6552`, spec `91dc3a2a3c03`, bevindingen: 1
  - laag: De toevoeging plaatst de toelichting over immateriële activa boven mutatie\_werkkapitaal, terwijl deze bij de daaropvolgende capex\_totaal-mapping hoort; verplaats de toelichting naar die mapping.
  - Tegelijk met de controles (item #2055): controles red in 78 s, review in 76 s
- Reviewronde 2: rol `[Loop] Review`, provider `codex`, model aangevraagd `gpt-6.1-sol`, uitgevoerd gpt-6.1-sol, oordeel PASS, score 10, gecontroleerde versie inhoud `feefb395fb96`, spec `91dc3a2a3c03`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #2060): controles green in 101 s, review in 50 s

### Acceptatieproeven

- Versie `4df14a9e34bd`: AKKOORD

### Eigenaarsbesluiten

- 2026-11-16 13:20:47: release geaccepteerd, archiveren gekozen

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
