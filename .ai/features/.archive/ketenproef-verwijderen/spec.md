# Ketenproef over de proefset verwijderen

**Status:** concept
**Doel:** AIMM heeft geen ketenproef over de proefset meer. De proef is geen essentiële test, en ze verbruikte
ongezien Erwins Claude-weeklimiet.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md):
alleen essentiële tests. Eerst wat kan weg.
**Methode met bron:** geen rekenwerk.

**Aanleiding.** `verify-proefset-live.sh` (13 december 2026, commit `d03d1481`) start per run een leeg wegwerpproject
met `AIMM_AI_PROVIDER=claude`. Daarin leest Claude alle documenten van 17 aandelen opnieuw, vier tegelijk, via
`claude -p --no-session-persistence`. Dat laat geen transcript en geen kostenregel achter. Op 14 december draaide de
proef vijf keer. In de run van 20:11 tot 21:02 steeg de weekmeter van het abonnement 5 punten, terwijl het meetbare
werk $3 was.

## Resultaat

1. **Weg:** `scripts/verify-proefset-live.sh`, `scripts/proefset-proef.py`, `scripts/proefset.tsv` en
   `project/evaluaties/proefset.md`, met elke verwijzing ernaar in `verify-select.sh`, de README's en `project/`.
2. **Regel:** in [workflow.md](../../../../.claude/rules/workflow.md) vervalt "en meldt als `dekking.md` andere aandelen
   toont dan gevraagd" en de zin "Een opdracht die de ketenproef uitbreidt, zet haar map in de stappentabel van dat
   script."
3. **Open opdrachten:** [beleggingen-en-leases](../../../bugfix/.archive/beleggingen-en-leases/report.md) verliest de regel
   `sh scripts/verify-proefset-live.sh --acceptatie`. De Acceptatie houdt wat Erwin zelf opent en ziet.

Wat de eigenaar daarna ziet: geen loop of agent start nog een ketenproef, en `scripts/` heeft geen proefsetbestanden.

## Meetbare acceptatie

- `sh scripts/verify-select.sh` slaagt op de branch.
- `git grep -nE "verify-proefset-live|proefset-proef|proefset\.tsv|proefset\.md|ketenproef|dekking\.md"` geeft
  niets buiten de geschiedenis: `.archive/`, `project/aimm_todo_archief.md`, de implementatieverslagen,
  `project/evaluaties/`, `project/opdrachten/`, `project/onderhoud/` en deze specs.

## Beoordeelbare acceptatie

- Er komt niets voor in de plaats: geen nieuwe proef, test of tweede route.
- Elke verwijzing die wegvalt, laat een kloppende zin achter.

## Beschermde invarianten

- Productcode verandert niet. De Claude-adapter en cijfers lezen blijven, op afroep.
- De overige verify-scripts, `verify-live-lib.sh` en `.promptmanager/acceptance-start.sh` blijven ongewijzigd; die
  volgen in [live-proeven-verwijderen](../live-proeven-verwijderen/spec.md).
- Unit- en integratietests blijven ongewijzigd.

## Acceptatietest eigenaar

Erwin opent `scripts/` op `main` na de release en ziet geen proefsetbestanden. De todo verwijst naar dit verslag.
