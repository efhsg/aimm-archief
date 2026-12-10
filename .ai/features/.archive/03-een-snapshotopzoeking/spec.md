# Eén snapshotopzoeking

**Doel** — De vijf snapshotopzoekingen in `analytics` delen één functie. De frontend krijgt de peildatum als ISO-tekst.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
DRY; geen nieuwe weigering.

**Aanleiding (toets van 02a).** `vind` in `analytics/marktinvoer.py:53`, `_vind` in `_run_input.py:316`, `_op_peildatum`
en `_vind` in `snapshotvariant.py:60` en `:70`, en `vind` in `basislijn.py:314`.
`MarketInputs` in `frontend/src/components/security-analyses.tsx:133–147` bouwt datums uit ongetypeerde delen.

## Resultaat

1. De vijf opzoekingen gebruiken één functie in `analytics` die zoekt op begrip, eventueel met periode of datum,
   en nul of meerdere treffers meldt aan de aanroeper. Filters en afhandeling blijven gelijk.
2. De analyse-API levert peildatums van marktinvoer als ISO-tekst (`YYYY-MM-DD`), ook bij bestaande runs.
   `MarketInputs` gebruikt de bestaande `formatDate`.

## Buiten deze opdracht

Selectie tussen bronnen ([04](../../04-bronvolgorde-zonder-keuzes/spec.md)).

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- De vijf opzoekingen onder Aanleiding filteren en tellen treffers via dezelfde functie.

## Beoordeelbare acceptatie

Tabblad Analyse toont peildatums van marktinvoer in elke run zoals elke andere datum.

## Beschermde invarianten

Bij dezelfde invoer blijven uitkomsten van nieuwe runs gelijk. Opgeslagen uitvoer en invoerhash blijven gelijk.
Het aantal testmethoden groeit niet.

## Acceptatietest eigenaar

Voorbereiding: `sh scripts/verify-ahold-keten-live.sh --acceptatie` zet Ahold met snapshot en een bestaande analyse klaar.
Erwin maakt een nieuwe analyse voor Ahold en ziet dezelfde marktinvoer en peildatum als bij de vorige.
