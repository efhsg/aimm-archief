# Herstelverslag documenten-actueel — R1-F1 en R1-F2

Deze stap onderzocht de twee blokkerende bevindingen tegen de vastgezette spec
`c5669c2c1f1df3bff253f6412a20bbc2ce726016c6aabbdf5e9d2596166d0f7d`.
De spec is ongewijzigd. Code en gerichte test zijn lokaal vastgelegd in `50bea42`.

## Regel, herstel en bewijs

| Bevinding | Geschonden regel | Wat deze stap deed en welk bewijs dat geeft |
|---|---|---|
| R1-F1 | Resultaat 3: de aanbevelingsopdracht gebruikt `Evidence.document_actualiteit`. | Onderzocht: `application/cli.py` kent alleen `aanbeveling vastleggen`; `_run_aanbeveling` leest aangeleverd advies van stdin. `application/analysis_decisions.py::aanbeveling_vastleggen` controleert en bewaart dat advies met citaten, maar stelt geen aanbeveling op en gebruikt geen actualiteit. Geen code gewijzigd voor deze bevinding: de vereiste aansluiting blijft ontbreken. |
| R1-F2 | Meetbare eis ketenproef: alleen de zoekbeurt op 28 november krijgt AI-zoektoegang; EODHD blijft dicht. | Vaste kandidaten, AI-zoekbeurt en nacontrole draaien nu in drie aparte Python-processen. Alleen de middelste krijgt het Claude-token via een subshell. De vaste kandidaten en nacontrole eisen een lege tokenomgeving; alle processen eisen afwezigheid van EODHD. `test_actualiteitsproef_isoleert_zoektoegang` bewijst de volledige procesvolgorde en afbreken bij de vaste kandidaten of de AI-zoekbeurt (3 gevallen). De live-proef voerde de vaste kandidaten zonder token uit; ook na het falen van de AI-stap bleef de API zonder beide toegangen. |

De Python-invoer staat nu binnen de aangeroepen hulpfuncties. Dat is nodig omdat
`verify-lib.sh::run` stdin voor het aangeroepen commando op `/dev/null` zet. Zo worden
de Python-proeven werkelijk uitgevoerd. De gerichte test gebruikt dezelfde stdin-grens
en controleert dat elk proces niet-lege, syntactisch geldige Python ontvangt.
De bestaande controle op elk ontbrekend label en de kalenderinvariant blijven behouden.

## Bestanden van deze stap

- `scripts/verify-ahold-keten-live.sh`: toegang per proces begrensd, Python-invoer via
  hulpfuncties, nacontrole leest de opgeslagen zoekrun via Evidence.
- `backend/tests/test_actualiteit_proeftoegang.py`: gerichte toegangstest met een
  synthetisch token en vervangen containergrens; geen netwerk of database.
- Dit verslag: uitsluitend werk en waarnemingen van deze herstelstap.

## Uitgevoerde controles

| Commando | Waargenomen resultaat | Log |
|---|---|---|
| Vanuit `backend`: `uv run --locked pytest -q tests/test_actualiteit_proeftoegang.py` | Exit 0; 3 geslaagd. | `artifacts/documenten-r1-gericht.log` |
| Vanuit `backend`: `uv run --locked ruff check tests/test_actualiteit_proeftoegang.py` en `uv run --locked ruff format --check tests/test_actualiteit_proeftoegang.py` | Exit 0 voor beide, na formatteren. | Terminal |
| Vanuit `backend`: `uv run --locked mypy tests/test_actualiteit_proeftoegang.py` | Exit 0; geen typefouten. | `artifacts/documenten-r1-mypy.log` |
| `sh -n scripts/verify-ahold-keten-live.sh`, `git diff --check` en `git show --check --oneline HEAD` op `50bea42` | Exit 0. | Terminal |
| `sh scripts/verify-select.sh` | Exit 0; noemt laag 1, integratiesuite en `verify-f2.6` voor het volledige verschil met main. Deze stap heeft laag 1, de integratiesuite en `verify-f2.6` niet gedraaid; de eerste twee zijn servercontroles in de lus. | Terminal |
| `PROMPTMANAGER_TASK_PATH=.ai/features/documenten-actueel sh scripts/verify-ahold-keten-live.sh --acceptatie` vóór de codecommit | Exit 1; schone-werkboomcontrole weigerde vóór de proef. | `artifacts/verify-ahold-keten-live-20261129T185941Z.log` |
| Hetzelfde commando op `50bea42` | Exit 1; warme basis hersteld met gelijke vingerafdruk, vaste 2025-kandidaten verwerkt zonder token; daarna `verouderd` met 2026-Q1/Q2/Q3 op 28 november. De AI-zoekrun eindigde `gereed`, maar leverde geen kandidaat voor 2026-Q3. De verplichte controle stopte daarop. De volledige keten tot `actueel` is niet bewezen. | `artifacts/verify-ahold-keten-live-20261129T190019Z.log` |
| Evidence-leescontrole via `docker compose exec -T api python -c …` na de mislukte proef | Exit 0; API zonder Claude-token en EODHD; status `verouderd`, uitsluitend 2026-Q3 ontbreekt. | `artifacts/documenten-r1-na-fout.log` |

## Open punten en feitelijke begrenzing

**R1-F1 blijft open en vraagt een specbesluit van de Director.** De bevinding is terecht,
maar uitvoering botst met de vereiste kwaliteit: alleen Evidence en de bestaande zoekrun
mogen veranderen. De bestaande advies-CLI aanpassen of een aanbevelingsopdracht bouwen
valt buiten die grens; het opstellen van aanbevelingen staat bovendien buiten de opdracht.
Er is daarom geen ongebruikte aanroep of nieuwe route toegevoegd om alleen de bevinding
te laten verdwijnen. Nodig is een aangepaste spec die de consument en toegestane
wijzigingen aanwijst, of de aansluiting naar een afzonderlijke opdracht verplaatst.

**De live-keten blijft onvolledig.** De AI kreeg 2026-Q3 als eerste gevraagde periode,
maar retourneerde daarvoor geen kandidaat. Q1 en Q2 zijn toegevoegd. De opgeslagen
perioden en kandidaatuitkomsten staan in `artifacts/documenten-r1-zoekresultaat.log`
(Evidence-leescontrole, exit 0). Geen extra zoekroute, bron of versoepelde controle
is toegevoegd. Een succesvolle ketenproef met het vereiste Q3-document blijft nodig.

**Correctie van de eerdere kalenderclaim.** De werkelijk teruggezette basis heeft
2025-Q3 van 30 juni tot 28 september (`artifacts/documenten-r1-kalender.log`,
Evidence-leescontrole, exit 0). De afgeleide periode eindigt op 27 september 2026;
haar 60-dagentermijn is 26 november. De eerdere verslagclaim dat 28 november strijdig
was met de termijnregel is ingetrokken. Deze stap wijzigde de afwijkende bestaande
kalenderfixtures niet. De live-proef is wel uitgevoerd en stopte op het ontbrekende
zoekresultaat, niet op de peildatum.
