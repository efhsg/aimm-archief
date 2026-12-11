# Evidence: smalle opslag-interfaces

**Doel** — Evidence hangt af van smalle opslag-interfaces, zonder dode parameters en zonder callback naar Securities.
Gedrag blijft gelijk. Stap 1–3 van het [opsplitsen van `evidence`](#volgorde).

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
Alleen structuur; geen gedragswijziging en geen nieuwe test.

**Aanleiding.** `_EvidenceStore` (`evidence/api.py:333–674`) bundelt 68 methoden uit alle clusters. `record_report`
heeft een parameter `normalizer` (`api.py:3392`, doorgegeven op `:3465`) die geen aanroeper meegeeft; het type
`ReportNormalizer` (`:250`) bestaat alleen daarvoor. `Evidence` krijgt een callback `esef_listing`
(`api.py:1606–1613`, gebouwd in `application/bootstrap.py:121`) om boekjaren af te leiden.

## Resultaat

1. **Deel-interfaces.** `_EvidenceStore` wordt een samenstelling van Protocols per cluster: leveringen en import,
   normalisatie en snapshots, documenten, cijferruns en rapporten zoeken, markt. `PostgresEvidenceStore` implementeert
   ze allemaal.
2. **Dode parameter weg.** `normalizer` en `ReportNormalizer`.
3. **Callback weg.** De methoden die boekjaren nodig hebben (`fiscal_years`, `document_actualiteit`,
   `aanbevelingspassages`, `record_observation`, `record_figure_run`) krijgen de ESEF-notering als argument, via het
   bestaande patroon `listings: SourceListings`. `application` zoekt de notering op (`use_cases.esef_listing`).

## Volgorde

Elke stap is een eigen branch: 07 (deze), [08](../08-bronnen-module/spec.md), [09](../09-normalisatie-module/spec.md),
[10](../10-analyse-uit-evidence/spec.md), [11](../11-evidence-facades/spec.md). Liefst na
[04](../.archive/04-bronvolgorde-zonder-keuzes/spec.md) en [10](../.archive/10-verwijderen-zonder-tegenhouders/spec.md), die code
weghalen.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt (ruff, mypy, `lint-imports`), net als de integratietests die
  `sh scripts/verify-select.sh main` noemt.
- `_EvidenceStore` declareert zelf geen methoden; `grep -n "esef_listing\|ReportNormalizer" backend/src/aimm/evidence`
  vindt niets.

## Beoordeelbare acceptatie

Elke deel-interface past op één scherm en hoort bij één stap.

## Beschermde invarianten

HTTP, CLI, database en het aantal testmethoden blijven gelijk.

## Acceptatietest eigenaar

Erwin opent het dossier van Ahold op aimm-dev en ziet alles zoals voor de release.
