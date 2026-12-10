# Analyse uit Evidence

**Doel** — `Evidence` levert opgeslagen gegevens; berekeningen erover zijn zuivere functies in
`aimm.normalization` of `aimm.analytics`. Gedrag blijft gelijk. Stap 7 van het opsplitsen van `evidence`.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
Alleen structuur; geen nieuwe test.

**Aanleiding.** Tien publieke methoden van `Evidence` rekenen in plaats van te lezen: `fiscal_years` (`api.py:1615`),
`document_actualiteit` (`:1626`), `aanbevelingspassages` (`:1634`), `missing_market_concepts` (`:2048`),
`market_company_context` (`:2056`), `market_source_passage` (`:2070`), `snapshot_close_listings` (`:2582`),
`snapshot_year_end_closes` (`:2606`), `close_range` (`:2636`) en `market_summary` (`:3241`).

## Resultaat

1. Per methode: `Evidence` houdt alleen het lezen; de berekening wordt een zuivere functie. Boekjaren, actualiteit en
   marktbegrippen gaan naar `aimm.normalization`, slotkoersen en marktsamenvatting naar `aimm.analytics`.
2. `application` leest uit `Evidence` en roept de functie aan.

## Buiten deze opdracht

Facades ([11](../11-evidence-facades/spec.md)); volgorde in [07](../07-evidence-opslag-interfaces/spec.md#volgorde).

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- Geen van de tien namen is nog een rekenende methode van `Evidence`.

## Beoordeelbare acceptatie

Elke publieke methode van `Evidence` leest of schrijft opgeslagen gegevens.

## Beschermde invarianten

HTTP, CLI, database, rapportinhoud en het aantal testmethoden blijven gelijk.

## Acceptatietest eigenaar

Erwin opent op aimm-dev het rapport van de nieuwste Ahold-analyse en ziet dezelfde inhoud.
