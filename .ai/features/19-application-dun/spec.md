# Application dun

**Doel** — `application` routeert en orkestreert. Rapportlogica staat in `report`, analyse-uitkomsten in `analytics`.
Gedrag blijft gelijk.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
Alleen structuur; geen nieuwe test.

**Aanleiding.** `application/rapport_schema.py` (2.491 regels) bouwt het rapportschema, met multiples-hulpen
(`:918`, `:1198`, `:1215`, `:1538`). De kruistoets van multiples `analyse_multiples` staat in `use_cases.py:1776`,
de koopstatus in `analysis_read.py` (`_koopgrens` `:198`, `q_status` `:303`, `koopstatus` `:310`, `_multiples` `:375`).

## Resultaat

1. `rapport_schema.py` verhuist naar `report`, achter de publieke API van `report`.
2. `analyse_multiples` en de koopstatus verhuizen naar de publieke API van `analytics`.
3. Een import-linter-contract: `application` gebruikt alleen de voordeur van `report` en `analytics`.

## Buiten deze opdracht

Het opsplitsen van `evidence` ([13](../13-evidence-opslag-interfaces/spec.md#volgorde)).

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt met het contract, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `backend/src/aimm/application/rapport_schema.py` bestaat niet meer.

## Beoordeelbare acceptatie

`application` bevat geen financiële berekening.

## Beschermde invarianten

HTTP, CLI, rapportinhoud en het aantal testmethoden blijven gelijk.

## Acceptatietest eigenaar

Erwin opent het rapport en tabblad Analyse van de nieuwste Ahold-analyse en ziet dezelfde inhoud en koopstatus.
