# Normalisatie als eigen module

**Doel** — Normaliseren is een eigen, zuivere module `aimm.normalization`: ruw → genormaliseerd, zonder I/O.
Gedrag blijft gelijk. Stap 6 van het opsplitsen van `evidence`.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
Alleen structuur; geen nieuwe test.

**Aanleiding.** `normalization.py` (1.567), `catalog.py` (528), `completeness.py` (1.503), `figures.py` (274),
`market.py` (82), `actualiteit.py` (186) en `html_text.py` (302) importeren alleen contracts, elkaar en de
standaardbibliotheek. Het import-linter-contract "geen infrastructuur" dekt `actualiteit` en `market` niet, en de
voordeurregel voor `application` evenmin. `application/rapport_schema.py:25` importeert `evidence.actualiteit` direct.

## Resultaat

1. **`aimm.normalization`** met die zeven bestanden en één publieke API. `evidence` (opslaan) gebruikt die API.
2. **Grens.** Het contract "geen infrastructuur" dekt de hele module; `application` gebruikt alleen de publieke API.
3. **Voordeur.** `rapport_schema.py` haalt `due_in_window` en `periods_until` uit die publieke API.

## Buiten deze opdracht

Analyselogica in `Evidence` ([10](../10-analyse-uit-evidence/spec.md)); volgorde in [07](../07-evidence-opslag-interfaces/spec.md#volgorde).

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt met de aangepaste contracten, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Geen bestand buiten `aimm.normalization` importeert een submodule ervan.

## Beoordeelbare acceptatie

Normalisatie is te lezen en te testen zonder database.

## Beschermde invarianten

`CATALOG_VERSION`, de normalisatieversies, HTTP, CLI, database en het aantal testmethoden blijven gelijk.

## Acceptatietest eigenaar

Erwin maakt op aimm-dev een snapshot voor Ahold en ziet dezelfde waarden als in het vorige.
