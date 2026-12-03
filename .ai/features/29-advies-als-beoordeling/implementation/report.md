# Bouwverslag — R3-F1: realisatie en prognose onderscheiden

## Herstel

Resultaat 2 vraagt de kasbrugrealisatie naast de prognose voor Basis J1. De adviesvraag
noemde alle cijfers in M modeluitkomsten en duidde daarmee ook het gerealiseerde bedrag
onjuist aan. Deze stap vervangt uitsluitend die algemene tekstpassage:

- `M.kasbrugtoets.gerealiseerd` is expliciet het gerealiseerde bedrag uit het bronboekjaar.
- `M.kasbrugtoets.basis_j1` is expliciet de modelprognose voor Basis J1.
- De schrijver krijgt de opdracht de realisatie niet als modeluitkomst te behandelen.

F blijft het afzonderlijke feitenblok. De bestaande instructie om eenmalige gebeurtenissen
met de vrije kasstroom uit F te vergelijken is ongewijzigd. Ook schema, validatie,
rapportindeling, UI, eerste-analysebeurt en de opgeslagen runwaarden zijn ongewijzigd.

## Bestaande dekking en uitvoering

`test_adviesbeurt_toetst_opgeslagen_run_met_model_en_jaarfeiten` onderscheidt al
EUR 2,22 miljard kasbrugrealisatie, de prognose voor Basis J1 en EUR 2,6 miljard vrije
kasstroom in F over 2025. De test bewaakt de afzonderlijke doorgifte; zij bewijst niet
hoe een echte schrijver de nieuwe instructie uitvoert. Die test en de ontbreekgevallen
zijn behouden. Voor deze ene tekstwijziging is geen test op letterlijke tekst toegevoegd.

Vanuit `backend/`, alle exitstatus **0**, logs onder
`artifacts/29-advies-als-beoordeling/r3-f1/`:

| Commando | Log |
|---|---|
| `uv run --locked ruff check src/aimm/application/aanbeveling_prompt.py` | `ruff-check.log` |
| `uv run --locked ruff format --check src/aimm/application/aanbeveling_prompt.py` | `ruff-format.log` |
| `uv run --locked mypy src/aimm/application/aanbeveling_prompt.py` | `mypy.log` |

Tests en `sh scripts/check.sh` zijn conform de bouwopdracht niet gestart. Er is geen nieuwe
Ahold-proef gestart; de inhoudelijke uitvoering op deze versie blijft onbekend.

## Aandachtspunten voor de geplande Ahold-herproef

Controleer in Analyse het expliciete rendement en de vergelijking met het omslaggewicht.
Controleer op pagina 3 en 5 de korte zelfstandige onderbouwingen met passende bronnen;
voor de eerder gelezen proefgegevens betreft de gebeurtenisvergelijking EUR 75–100 miljoen
tegenover EUR 2,6 miljard vrije kasstroom over 2025. De kasbrugrealisatie mag daarbij
niet als prognose of als die F-kasstroom worden voorgesteld.

De afzonderlijke [veldpadbevinding](veldpadbevinding.md) blijft beschikbaar. Noteer bij de
herproef expliciet of die fout terugkomt; deze stap levert daarover geen nieuw bewijs.

**Afzonderlijke rapportbug R3-F2, te vermelden bij het proefaanbod:** bij een USD-slotkoers
kan het bestaande rapport EUR 2,22 miljard kasbrugrealisatie nog als USD tonen, terwijl de
adviesvraag EUR vermeldt. Deze rapportbug is hier niet hersteld: de opdracht behoudt het
rapport. Zij moet afzonderlijk zichtbaar blijven naast het resultaat van de adviesvraag.

## Gewijzigde bestanden

- `backend/src/aimm/application/aanbeveling_prompt.py`: één tekstpassage vervangen.
- `project/aimm_todo.md` en dit verslag: administratie van deze stap.

De spec is niet gewijzigd; SHA-256:
`de37e19236c40e9b3d6c312d010a41a0295a66a7687cd57911d3f2f5921e0bd2`.
