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
