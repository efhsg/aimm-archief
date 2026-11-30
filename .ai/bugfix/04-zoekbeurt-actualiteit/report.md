# Aanbevelingsopdracht mislukt omdat haar zoekbeurt de ontbrekende perioden mist

**Status:** open
**Vastgelegd:** 30 november 2026 (rapport van analyse 17: Kwaliteit, Kans, Risico en Volgmoment ontbreken)
**Herkomst:** aimm-dev, alleen gelezen: `application.aanbevelingsopdrachten` en `evidence.report_searches` van
30 november 11:04. Ahold is het proefgeval; het gedrag geldt voor elk aandeel.
**Git-basis bij onderzoek:** `e2c8fce`
**Spec:** [Aanbevelingsopdracht](../../features/.archive/aanbeveling-opdracht/spec.md), Resultaat 2;
[Actuele documenten](../../features/.archive/documenten-actueel/spec.md)

## Symptoom

Na een nieuwe analyse eindigt de aanbevelingsopdracht met ‘mislukt: Documenten niet actueel: 2026-Q1, 2026-Q2’.
Er komt geen aanbeveling, dus het rapport toont op pagina 1 alleen `[ontbreekt: …]` bij Kwaliteit, Kans, Risico
en Volgmoment, en het advies uit de modelzone.

De zoekbeurt vroeg twaalf perioden: 2026-Q3, -Q2 en -Q1 vooraan, daarna 2022 en acht perioden van 2024–2025
waarvoor al documenten waren. Het model gaf tien kandidaten: 2026-Q3 (toegevoegd) en negen voor de oudere
perioden, zes daarvan al aanwezig. Voor 2026-Q1 en -Q2 gaf het niets. Een tweede poging is er niet.

## Oorzaak

- `start_aanbeveling_report_search` (`backend/src/aimm/application/use_cases.py`) gebruikt
  `Evidence.start_report_search` met peildatum. Die voegt `search_labels` (afgeleide perioden buiten de kalender en
  hun ongedekte voorganger) samen met alle perioden met een open vereiste combinatie (`open_requirements`), tot
  `REPORT_SEARCH_MAX_PERIODS` (12). De beurt vraagt zo ook perioden die voor de actualiteit niet tellen. Dat dit
  het model deed missen, is niet bewezen: 2026-Q1 en -Q2 stonden vooraan en vielen niet weg door de grens.
- `aanbevelingsopdracht.uitvoer` zoekt één keer. Blijft het dossier verouderd, dan eindigt
  `_wacht_op_passages` direct als ‘mislukt’, ook als alleen de zoekbeurt een periode miste. Dit is de
  eigenlijke oorzaak.

## Gewenst gedrag

- De zoekbeurten van de aanbevelingsopdracht vragen alleen de perioden die de actualiteit op de peildatum nodig
  heeft: de perioden die `document_actualiteit` als ontbrekend noemt (ook kalenderperioden), samen met
  `search_labels`; niet de perioden van open vereiste combinaties. Dat is een expliciete keuze die alleen
  `start_aanbeveling_report_search` meegeeft; andere aanroepen met peildatum (Rapporten zoeken, de ketenproef)
  blijven gelijk.
- Is het dossier na die beurt en de extractie van de toegevoegde documenten nog verouderd, dan doet de opdracht
  precies één extra zoekbeurt, alleen voor de perioden die dan nog ontbreken. Pas daarna eindigt ze als
  ‘mislukt’ met de bestaande reden.
- Dit wijkt bewust af van [Actuele documenten](../../features/.archive/documenten-actueel/spec.md), Resultaat 4
  (een zoekbeurt met peildatum vraagt ook de open perioden van nu), alleen voor deze opdracht, en van
  [Aanbevelingsopdracht](../../features/.archive/aanbeveling-opdracht/spec.md), Resultaat 2 (één zoekbeurt).
- Verder blijven gelijk: de actualiteitsregel, de wachttijd op extractie, het opdrachtslot (alleen de laatste
  opdracht schrijft) en het zoekprompt. Geen migratie, geen catalogus- of rekenversiewijziging.

## Acceptatie

- **Integratietests** via `_aanbeveling_achtergrond` met een nagebootste zoeker die de gevraagde perioden
  vastlegt, voor een aandeel waarvan andere perioden open combinaties hebben en waarvan één ontbrekende periode al
  in de kalender staat:
  - de eerste beurt vraagt alleen de perioden van de actualiteit, die kalenderperiode ook; de zoeker mist er één,
    de tweede beurt vraagt alleen die ene en vindt haar, en de opdracht eindigt ‘gereed’ met een aanbeveling;
  - de zoeker vindt de periode nooit: precies twee beurten en ‘mislukt’ met ‘Documenten niet actueel: <periode>’.
- `sh scripts/check.sh` slaagt.

Erwin hoeft in de lus niets te openen; de servercontroles leveren het bewijs. Na de release start hij in Analyse
bij een analyse zonder advies **Aanbeveling opstellen** en ziet hij het advies met de vier oordelen in het rapport.

## Reparatie

**Oorzaak.** De aanbevelingsopdracht zocht één keer en met de perioden van `Evidence.start_report_search`
met peildatum: open vereiste combinaties plus `search_labels`. Een ontbrekende periode die al in de kalender
staat, komt in `search_labels` niet voor (die slaat kalenderlabels over) en hoort alleen via een open combinatie
in de beurt. In de proef vroeg de oude code daardoor alleen 2025, 2025-Q1 t/m -Q4 en niet de ontbrekende
2026-Q2 en -Q3. Bleef het dossier verouderd, dan eindigde `_wacht_op_passages` direct als ‘mislukt’.

**Wijziging.**
- `Evidence.start_report_search` (`backend/src/aimm/evidence/api.py`) krijgt de keyword-optie
  `alleen_actualiteit`. Met peildatum vraagt de beurt dan `actualiteit(...).missing` (ook kalenderperioden)
  samen met `search_labels`, zonder de perioden van open vereiste combinaties. Zonder de optie is het gedrag
  gelijk; alleen `start_aanbeveling_report_search` (`use_cases.py`) geeft haar mee.
- `aanbevelingsopdracht.uitvoer` leest na de eerste beurt (met extractie van de toegevoegde documenten) de
  actualiteit opnieuw. Is die `verouderd`, dan volgt precies één extra beurt via dezelfde route; die vraagt
  zo alleen de perioden die dan nog ontbreken. Daarna eindigt `_wacht_op_passages` zoals voorheen.
- Test: `test_extra_zoekbeurt_vraagt_alleen_de_nog_ontbrekende_periode` in
  `backend/tests/test_aanbevelingsopdracht_integration.py`, via `_aanbeveling_achtergrond` voor Ahold met
  kalender 2025–2026 en open combinaties op de 2025-perioden; 2026-Q2 en -Q3 (beide kalenderperioden)
  ontbreken. Parameter `q2_gevonden=True`: beurten `[{2026-Q2, 2026-Q3}, {2026-Q2}]`, opdracht ‘gereed’ met
  één aanbeveling. `False`: dezelfde twee beurten en ‘mislukt’ met ‘Documenten niet actueel: 2026-Q2’.
  De hulpfunctie `dekking` neemt daarvoor `zonder` als tuple.

**Controles (deze stap).**
- Zonder de codewijziging (alleen de nieuwe test): `docker compose run --build --rm test pytest -m integration
  -n 0 -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py -k extra_zoekbeurt`: exit 1,
  2 failed; de eerste beurt vroeg `{2025, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4}`.
- Met de wijziging: `tests/test_aanbevelingsopdracht_integration.py` (integratie, serieel): exit 0, 6 passed.
- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’.

**Herstel R1-F1.**
- *Geschonden regel:* een nieuwere zoekrun die de eerste beurt van de opdracht inhaalt (bijvoorbeeld
  Rapporten zoeken), moet haar resultaat zelf kunnen verwerken. De extra beurt startte via
  `Evidence.start_report_search` en markeerde die lopende zoekrun als ‘mislukt’ (ingehaald). Daardoor
  weigerde `run_report_search` haar kandidaten voordat ze werden opgehaald.
- *Wijziging:* `uitvoer` roept `actualiseren(extra)` aan: `False` voor de eerste beurt en `True` voor de
  extra beurt. `start_aanbeveling_report_search` krijgt `extra` en start bij `extra` geen zoekrun zolang de
  laatste zoekrun van het effect nog `bezig` is. Die toets gebruikt de nieuwe
  `Evidence.report_search_running`, die eerst het startslot van de zoekruns neemt. Dat slot blijft tot de
  commit staan en is hetzelfde advisory-slot dat `start_report_search` in dezelfde transactie opnieuw neemt.
  Een start van Rapporten zoeken tussen de toets en de start kan er daardoor niet tussendoor. De eigen eerste
  beurt van de opdracht is dan al klaar of ingehaald, dus een zoekrun die `bezig` is, is altijd een andere en
  nieuwere. Zonder die extra beurt eindigt de opdracht zoals voorheen met ‘Documenten niet actueel’. De
  eerste beurt en Rapporten zoeken veranderen niet.
- *Test:* `test_extra_zoekbeurt_vraagt_alleen_de_nog_ontbrekende_periode` heeft nu de gevallen `gevonden`,
  `gemist` en `ingehaald`. In `ingehaald` start Rapporten zoeken (`use_cases.start_report_search` met
  peildatum) tijdens de eerste beurt. De zoeker krijgt dan maar één aanbevelingsbeurt. Na de opdracht is de
  handmatige zoekrun nog de laatste en `bezig`. `run_report_search` op die zoekrun eindigt daarna `gereed`.
  De unittest-stub `zoek` in `test_aanbevelingsopdracht.py` neemt het argument mee. In deze opzet vraagt
  Rapporten zoeken 2026-Q2 niet, omdat die route bewust gelijk blijft. De test toetst daarom of de zoekrun
  zelf afrondt, en niet of zij een Q2-kandidaat toevoegt.

**Controles (herstel R1-F1).**
- Zonder de toets in `start_aanbeveling_report_search` (tijdelijk `if False:`): `docker compose run --build
  --rm test pytest -m integration -n 0 -p no:cacheprovider tests/test_aanbevelingsopdracht_integration.py
  -k extra_zoekbeurt` gaf 1 failed en 2 passed. `[ingehaald]` faalde op `assert 2 == 1`: de extra beurt
  vroeg opnieuw `{2026-Q2, 2026-Q3}`.
- Met de wijziging gaven `tests/test_aanbevelingsopdracht_integration.py` en `tests/test_aanbevelingsopdracht.py`
  (unit en integratie, serieel) exit 0 en 46 passed.
- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’.
