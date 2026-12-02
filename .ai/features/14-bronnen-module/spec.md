# Bronnen als eigen module

**Doel** — Halen is een eigen module `aimm.sources`: alle bronadapters achter poort-interfaces, zonder import van
een andere AIMM-module. Gedrag blijft gelijk. Stap 4–5 van het opsplitsen van `evidence`.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
Alleen structuur; geen nieuwe test.

**Aanleiding.** De adapters staan in `evidence/adapters` (eodhd, esef, web, pdf_text, files, codex, claude,
figure_prompt, report_prompt; samen ongeveer 2.000 regels). Ze importeren alleen `evidence.contracts` en elkaar,
behalve `adapters/esef.py:34`, dat `esef_mapped`, `esef_retained_block` en `esef_segment_block` uit
`normalization.py` haalt (`:735–766`).

## Resultaat

1. **ESEF los van normalisatie.** De ESEF-adapter levert ruwe feiten; de mapping en blokken gebeuren in normalisatie.
2. **`aimm.sources`.** De adapters verhuizen, met de poort-interfaces en ruwe brontypen die ze nodig hebben.
   `evidence` importeert die typen uit `aimm.sources`. `adapters/postgres.py` blijft in `evidence` (opslaan).
3. **Grens.** Een import-linter-contract in `backend/pyproject.toml`: `aimm.sources` importeert geen andere
   AIMM-module; alleen `application.bootstrap` importeert de adapters.

## Buiten deze opdracht

Normalisatie als module ([15](../15-normalisatie-module/spec.md)); volgorde in [13](../13-evidence-opslag-interfaces/spec.md#volgorde).

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt met het nieuwe contract, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `backend/src/aimm/evidence/adapters` bevat alleen `postgres.py`.

## Beoordeelbare acceptatie

Een nieuwe bron toevoegen raakt alleen `aimm.sources` en `bootstrap`.

## Beschermde invarianten

HTTP, CLI, database, importresultaten en het aantal testmethoden blijven gelijk.

## Acceptatietest eigenaar

Erwin start op aimm-dev een import voor Ahold en ziet dezelfde leveringen als bij de vorige import.
