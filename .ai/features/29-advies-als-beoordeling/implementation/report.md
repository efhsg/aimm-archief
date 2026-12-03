# Bouwverslag — Herstel R1-F1: valuta van de kasbrug

## Regel en herstel

Resultaat 2 vereist kasbrugbedragen in hun eigen valuta en een expliciete melding wanneer
een onderdeel ontbreekt. De adviesvraag labelde beide bedragen met de slotkoersvaluta.
Deze stap vervangt die herkomst per bedrag:

- **Gerealiseerd:** de valuta komt uit
  `run.uitvoer.kasbrugtoets.herkomst.operationele_kasstroom.valuta`. De bestaande
  kasbrugberekening bewaart hier de snapshotherkomst van het bijbehorende boekjaar.
  Daardoor krijgt EUR 2,22 miljard geen USD-label wanneer de slotkoers in USD staat.
- **Basis J1:** de valuta komt uit
  `run.opgeloste_invoer.herkomst["opening.omzet"].valuta`. Het model bouwt de omzet en
  kasbedragen vanuit die openingsomzet op. De valuta van de slotkoers of het historische
  bedrag bepaalt dit label niet.
- **Ontbrekende valuta:** het betreffende bedrag houdt zijn runwaarde en krijgt de
  eenheid `ontbrekend`. De vraag gaat door; er is geen nieuwe weigering of omrekening.

## Dekking

De bestaande test `test_adviesbeurt_toetst_opgeslagen_run_met_model_en_jaarfeiten` is
uitgebreid met vier gevallen naast haar drie bestaande kasstroomnaamvarianten:

1. USD-slotkoers naast gerealiseerde EUR-kasbrug en EUR-modelomzet.
2. USD-slotkoers, gerealiseerde EUR-kasbrug en GBP-modelomzet: beide kaslabels volgen hun
   eigen bron.
3. Aanwezig gerealiseerd bedrag zonder bronvaluta, terwijl koers- en modelvaluta bekend zijn.
4. Aanwezig modelbedrag zonder bronvaluta, terwijl koers- en gerealiseerde valuta bekend zijn.

De test gebruikt brongegevens over 2025 en een ouder boekjaar met een andere valuta. Zij
blijft via de bestaande adviesopdracht controleren wat de schrijver ontvangt, dat slechts
één beurt plaatsvindt, dat het testantwoord wordt vastgelegd en dat de run ongewijzigd blijft.
Zonder het herstel zouden de vier extra gevallen op de valuta-eenheden falen.

`test_adviesbeurt_gaat_door_met_ontbrekende_beoordelingsinvoer` eist nu tevens expliciet
`ontbrekend` als eenheid bij afwezige valutaherkomst. Deze tests zijn in deze stap niet
uitgevoerd; hun resultaat blijft onbekend.

## Uitvoering

Vanuit `backend/`, alle exitstatus **0**. Logs staan onder
`artifacts/29-advies-als-beoordeling/r1-f1/`:

| Commando | Log |
|---|---|
| `uv run --locked ruff format --check src/aimm/application/aanbeveling_prompt.py tests/test_aanbevelingsopdracht.py` | `ruff-format.log` |
| `uv run --locked ruff check src/aimm/application/aanbeveling_prompt.py tests/test_aanbevelingsopdracht.py` | `ruff-check.log` |
| `uv run --locked mypy src/aimm/application/aanbeveling_prompt.py tests/test_aanbevelingsopdracht.py` | `mypy.log` |

Volgens de bouwopdracht zijn geen tests gestart. Ook `sh scripts/check.sh` is niet gestart,
omdat dit tests uitvoert. Het resultaat van die controle op dit herstel blijft open.

## Bestanden en resterend bewijs

Gewijzigd: `backend/src/aimm/application/aanbeveling_prompt.py`,
`backend/tests/test_aanbevelingsopdracht.py`, `project/aimm_todo.md` en dit verslag.
De todo bevat één regel voor deze feature met een link naar het verslag.

Deze stap wijzigt uitsluitend de valutaherkomst in de adviesvraag en de bijbehorende
testdekking en administratie. Gedragsbewijs uit de tests en een daadwerkelijk opgesteld
advies zijn hier niet uitgevoerd. De spec is niet gewijzigd; SHA-256:
`de37e19236c40e9b3d6c312d010a41a0295a66a7687cd57911d3f2f5921e0bd2`.
