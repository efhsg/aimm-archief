# Eén snapshotopzoeking

**Doel** — `analytics` zoekt een waarde in een snapshot op één manier op. De frontend krijgt de peildatum als
ISO-tekst.

**Vereiste kwaliteit** — De [principes](../../../CLAUDE.md#principes) en [testing.md](../../../.claude/rules/testing.md).
DRY; geen nieuwe weigering.

**Aanleiding (toets van 02a).** Er zijn vier opzoekingen: `vind` in `analytics/marktinvoer.py:51` (eerste treffer,
eigen regels voor peildatum en boekjaareinde), `_vind` in `_run_input.py:232` (precies één treffer en een
eenheidscontrole), `_vind` in `snapshotvariant.py:64` (precies één treffer) en `_op_peildatum` (`:55`).
`MarketInputs` in `frontend/src/components/security-analyses.tsx:116–133` bouwt een datum uit ongetypeerde delen.

## Resultaat

1. Eén functie in `analytics` zoekt op begrip en periode (boekjaar of peildatum) en meldt geen of meerdere
   treffers. De vier plekken gebruiken haar.
2. De API levert de peildatum van de marktinvoer als ISO-tekst; `MarketInputs` gebruikt de bestaande `formatDate`.

## Buiten deze opdracht

Selectie tussen bronnen ([04](../04-bronvolgorde-zonder-keuzes/spec.md)).

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- `grep -rn "def _\?vind\|def _op_peildatum" backend/src/aimm/analytics` vindt één functie.

## Beoordeelbare acceptatie

Tabblad Analyse toont de peildatum van de marktinvoer zoals elke andere datum.

## Beschermde invarianten

Uitkomsten van nieuwe runs zijn gelijk aan die van dezelfde invoer vóór de wijziging; het aantal testmethoden groeit niet.

## Acceptatietest eigenaar

Erwin maakt een nieuwe analyse voor Ahold en ziet dezelfde marktinvoer en peildatum als bij de vorige.
