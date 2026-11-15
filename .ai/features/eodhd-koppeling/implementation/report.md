# EODHD-koppeling op einddatum — Verslag van de bouwstap

**Spec:** [spec.md](../spec.md), SHA-256 `0639394f…f5f59`, broncommit `80270bc`.
**Branch:** `delivery/run-150-eodhd-koppeling`. Dit verslag beschrijft alleen de bouwstap.
Niets draaide tegen `aimm-dev`.

## Wijzigingen

| Bestand | Wijziging |
|---|---|
| `backend/src/aimm/evidence/completeness.py` | Nieuwe `_eodhd_links` (gebruikt door `confirm`): de vastgelegde EODHD-sleutels, aangevuld voor elke periode zonder sleutel met de enige EODHD-sleutel van dezelfde soort uit de waarden binnen `EODHD_KEY_DAYS = 7` dagen van haar einde. Een sleutel die al vastgelegd is, of die bij meer dan één periode zonder sleutel zou passen, koppelt niet. Bevestiging, keuzes (`_disputed`) en snapshots lopen via `confirm`. Module- en functiedocstring beschrijven de regel |
| `backend/src/aimm/evidence/contracts.py` | Docstring van `FiscalPeriodInput.eodhd_key` beschrijft de koppeling zonder sleutel |
| `backend/tests/test_bevestiging.py` | Meetbare acceptatie 1 en 2 (stroom 2020 op `2020-12-31`, stand 2025 op 2025-12-28, `bevestigd` met ESEF, `één bron` zonder), 3 (expliciete sleutel bij een andere periode; periode met eigen sleutel krijgt geen tweede) en 4 (8 dagen koppelt niet, precies 7 wel, twee sleutels binnen 7 dagen geen van beide) |
| `scripts/verify-f2.9-live.sh` | Boekjaar 2024 vastgelegd zonder `--eodhd 2024-12-31`; 2025 houdt zijn sleutel; verwachtingen ongewijzigd |

Geen migratie, geen nieuwe dependency, geen wijziging van API of frontend.

## Bewijs

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Gerichte tests | `uv run pytest -q tests/test_bevestiging.py` (in `backend/`) | 0 | `17 passed`; tegen de oude `completeness.py` faalden de tests voor acceptatie 1/2 en 4, die voor 3 (bestaand gedrag) slaagde |
| Unit-tests backend | `uv run pytest -q -m "not integration"` | 0 | `316 passed, 151 deselected` |
| Lint en typen | `uv run ruff check src tests`, `uv run mypy` op de gewijzigde bestanden | 0 | geen bevindingen |
| Selectie | `sh scripts/verify-select.sh` | 0 | `check.sh`, `test`, `verify-f2.6.sh` |
| F2.6 | `sh scripts/verify-f2.6.sh` op `e86e8eb` | 0 | `F2.6 VERIFICATIE GESLAAGD`, log `artifacts/verify-f2.6-20261115T133044Z.log` |

Volgens testing.md draaide ik als bouwer niet `check.sh` en de integratiesuite (`test`); die
draait de server. `verify-f2.9-live.sh` is de Acceptatietest eigenaar en draaide niet (geen
betaalde request in de bouwstap). Logs onder `artifacts/` verdwijnen met de worktree.

## Zelfcontrole

Geen punten. Normaal geval (boekjaar zonder sleutel, één sleutel binnen 7 dagen) en faalgevallen
(geen, twee of een al vastgelegde sleutel) doorgelopen; `_link_periods` blijft de dubbele
koppeling weigeren, en de afgeleide koppelingen kunnen die fout niet geven omdat een sleutel
maar bij één periode mag passen. Invarianten getoetst: alleen dezelfde soort, esef-leidend-1
ongewijzigd (alleen de koppeling verandert).

## Open punten

- De live-proef (`verify-f2.9-live.sh`) is nog niet gedraaid; zij bewijst de afgeleide
  koppeling op echte data.

## Herstelronde 1 (R1-F1)

**Geschonden regel:** keuze 1 en Meetbare acceptatie 4. Een periode zonder sleutel koppelt
alleen als precies één EODHD-sleutel binnen 7 dagen ligt. `_eodhd_links` haalde de vastgelegde
sleutels weg vóór het tellen. Een nabije sleutel die expliciet bij een andere periode hoort,
telde daardoor niet mee. Dan koppelde de tweede nabije sleutel toch.

**Herstel** (`a7f99bd`, start `2b07565`): `_eodhd_links` telt eerst alle nabije sleutels van
dezelfde soort, ook de vastgelegde. Daarna koppelt de enige nabije sleutel alleen als ze niet
vastgelegd is en bij geen andere periode zonder sleutel past. De docstring zegt dat de
vastgelegde sleutel meetelt. `test_zonder_sleutel_koppelt_niet_buiten_7_dagen_of_bij_twee_sleutels`
dekt nu ook het gereproduceerde geval: 2024 legt `2025-12-31` vast, 2025 zonder sleutel heeft ook
`2026-01-04` binnen 7 dagen en koppelt aan geen van beide.

| Controle | Commando | Exit | Uitkomst |
|---|---|---|---|
| Nieuwe assertie vóór herstel | `uv run pytest -q tests/test_bevestiging.py` (in `backend/`) | 1 | `1 failed, 16 passed`: de nieuwe assertie faalde |
| Gerichte tests na herstel | idem | 0 | `17 passed` |
| Unit-tests backend | `uv run pytest -q -m "not integration"` | 0 | `316 passed, 151 deselected` |
| Lint, formattering en typen | `uv run ruff check src tests`, `uv run ruff format --check src tests`, `uv run mypy` op de gewijzigde bestanden | 0 | geen bevindingen |
| Selectie op de herstel-diff | `sh scripts/verify-select.sh 2b07565` | 0 | alleen `check.sh` en `test`; die draait de server |

Zelfcontrole herstel-diff: geen punten. Doorgelopen: één nabije sleutel die vastgelegd is
(geen koppeling, zoals in `test_een_vastgelegde_sleutel_gaat_voor`), twee nabije sleutels
waarvan één vastgelegd (geen koppeling) en een vrije enige sleutel (koppeling).
