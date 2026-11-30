# Aanbevelingsopdracht mislukt omdat haar zoekbeurt de ontbrekende perioden mist

**Status:** open
**Vastgelegd:** 30 november 2026 (rapport van analyse 17: Kwaliteit, Kans, Risico en Volgmoment ontbreken)
**Herkomst:** aimm-dev, alleen gelezen: `application.aanbevelingsopdrachten` en `evidence.report_searches` van
30 november 11:04. Ahold is het proefgeval; het gedrag geldt voor elk aandeel.
**Git-basis bij onderzoek:** `e2c8fce`
**Spec:** [Aanbevelingsopdracht](../../../features/.archive/aanbeveling-opdracht/spec.md), Resultaat 2;
[Actuele documenten](../../../features/.archive/documenten-actueel/spec.md)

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
- Dit wijkt bewust af van [Actuele documenten](../../../features/.archive/documenten-actueel/spec.md), Resultaat 4
  (een zoekbeurt met peildatum vraagt ook de open perioden van nu), alleen voor deze opdracht, en van
  [Aanbevelingsopdracht](../../../features/.archive/aanbeveling-opdracht/spec.md), Resultaat 2 (één zoekbeurt).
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

**Herstel R2-F1 en R2-F2.**
- *Geschonden regel (R2-F1):* een lopende, nieuwere zoekrun moet haar kandidaten zelf kunnen verwerken.
  `Evidence.report_search_running` keek alleen naar de laatst gestarte zoekrun (`started_at`). Rapporten zoeken
  neemt `now` vóór het startslot. Commit die start pas na de eerste beurt, dan is de eerste beurt de ‘laatste’.
  De toets zag dan niets lopen, en de extra beurt haalde de handmatige zoekrun in.
- *Wijziging (R2-F1):* `report_search_running` toetst onder hetzelfde startslot of *een* zoekrun van het
  effect `bezig` is (`report_searches`). `start_report_search` zet bij elke start alle lopende zoekruns op
  ‘mislukt’. Er loopt dus hooguit één, en de volgorde van `started_at` doet er niet meer toe.
- *Geschonden regel (R2-F2):* is het dossier na de eerste beurt nog verouderd, dan volgt precies één extra beurt
  voor de perioden die dan nog ontbreken. Loopt er een andere zoekrun, dan sloeg `start_aanbeveling_report_search`
  die beurt over (`return None`). De opdracht eindigde dan direct met ‘Documenten niet actueel’.
- *Wijziging (R2-F2):* bij `extra` en een lopende zoekrun geeft `start_aanbeveling_report_search` nu
  `ZoekrunLooptError` (`use_cases.py`). De nieuwe `_extra_zoekbeurt` (`aanbevelingsopdracht.py`) wacht dan met
  het bestaande pollinterval tot die zoekrun klaar is. Daarna leest zij de actualiteit opnieuw. Is het dossier dan
  nog verouderd, dan doet zij de ene extra beurt. Is het niet meer verouderd, of is de opdracht niet meer de
  laatste, dan doet zij geen beurt. De wachttijd is begrensd door `_ZOEKRUN_WACHTTIJD` (1200 s: de time-out van
  de zoekbeurt van 900 s plus het ophalen). Na die tijd eindigt de opdracht zoals voorheen, via
  `_wacht_op_passages`. Een zoekrun die bij een herstart op `bezig` bleef staan, houdt de opdracht zo niet eeuwig
  vast. De toets staat onder het startslot. Een handmatige start die vlak vóór de extra beurt komt, laat de
  opdracht dus opnieuw wachten; de handmatige zoekrun wordt niet ingehaald.
- *Test:* het geval `ingehaald` van `test_extra_zoekbeurt_vraagt_alleen_de_nog_ontbrekende_periode` volgt nu
  beide bevindingen. Rapporten zoeken start tijdens de extractie van de eerste beurt (die 2026-Q3 toevoegde), met
  een `started_at` van vóór die beurt. Tijdens het wachten van de opdracht (`aanbevelingsopdracht.sleep`
  vervangen) rondt de handmatige zoekrun zelf af, en wel `gereed`. Daarna vraagt de opdracht precies één extra
  beurt `{2026-Q2}` en eindigt ze ‘gereed’ met een aanbeveling. Voor alle drie de gevallen is de verwachting nu
  `[{2026-Q2, 2026-Q3}, {2026-Q2}]`.

**Controles (herstel R2-F1 en R2-F2).**
- Met de wijziging: `docker compose run --build --rm test pytest -m integration -n 0 -p no:cacheprovider
  tests/test_aanbevelingsopdracht_integration.py -k extra_zoekbeurt`: exit 0, 3 passed.
- Met `report_search_running` tijdelijk terug op de laatste zoekrun: 1 failed, 2 passed. `[ingehaald]` faalde,
  want de handmatige zoekrun stond nog op `bezig` en was dus ingehaald.
- Zonder het wachten (bij `ZoekrunLooptError` direct terug): 1 failed, 2 passed. `[ingehaald]` faalde op
  `[{2026-Q2, 2026-Q3}] == [{2026-Q2, 2026-Q3}, {2026-Q2}]`, omdat de extra beurt ontbrak.
- `tests/test_aanbevelingsopdracht_integration.py` en `tests/test_aanbevelingsopdracht.py` (unit en
  integratie, serieel): 46 passed.
- `sh scripts/check.sh`: exit 0, ‘LAAG 1 GESLAAGD’.

<!-- promptmanager-loop-run-trace run=249 -->
### Runspoor looprun #249

Dit runspoor vat het opgeslagen bewijs van looprun #249 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 249
- Keten: `Bugfixlus`
- Branch: `delivery/run-249-04-zoekbeurt-actualiteit` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `c37faf22f278`, spec `6dbcbe6ea2a4`

#### Release

- Releasecommit: `26e85cb8426e`
- Mergecommit: `a16e0b57904c`
- Gedeployde commit: `a16e0b57904c`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Opdracht `sh scripts/check.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c37faf22f278`, spec `6dbcbe6ea2a4`
- Opdracht `docker compose run --build --rm test`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `c37faf22f278`, spec `6dbcbe6ea2a4`
- Eerdere controlerondes: 2

#### Hoofdbranch

- Hoofdbranch `534f393bf526` samengevoegd vóór de review: merge `6a4375aae062`
- Controles op het samengevoegde resultaat (item #4121): uitkomst green
- Hoofdbranch `d7ea39112868` samengevoegd vóór de review: merge `26e85cb8426e`
- Controles op het samengevoegde resultaat (item #4129): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 7, gecontroleerde versie inhoud `27a343a27fb2`, spec `6dbcbe6ea2a4`, bevindingen: 1
  - hoog: Als ‘Rapporten zoeken’ de eerste aanbevelingszoekrun voor hetzelfde aandeel inhaalt en 2026-Q2 nog ontbreekt, moet die nieuwere zoekrun zijn resultaat kunnen verwerken, maar de extra beurt markeert hem via 'evidence/adapters/postgres.py:1995' als ‘mislukt’, waardoor 'application/use\_cases.py:1253' …
  - Tegelijk met de controles (item #4110): controles green in 121 s, review in 118 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 6, gecontroleerde versie inhoud `8b56e644d0ca`, spec `6dbcbe6ea2a4`, bevindingen: 2
  - hoog: Een handmatige zoekrun die de eerste aanbevelingszoekrun inhaalt, moet haar geldige kandidaat kunnen verwerken, maar als haar 'started\_at' vóór het startslot is vastgelegd ('application/http.py:1865') en haar transactie pas na de eerste beurt commit, selecteert 'latest\_report\_search' de inmiddels m…
  - hoog: Als de eerste beurt 2026-Q3 toevoegt en een handmatige zoekrun tijdens de extractie start en bij de hertoets nog bezig is, moet de aanbevelingsopdracht bij ontbrekend 2026-Q2 precies één extra beurt voor Q2 doen, maar 'return None' slaat die beurt over en '\_wacht\_op\_passages' beëindigt de opdracht …
  - Tegelijk met de controles (item #4121): controles green in 123 s, review in 67 s
- Reviewronde 3: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.2-sol`, uitgevoerd gpt-6.2-sol, oordeel FAIL, score 8, gecontroleerde versie inhoud `c37faf22f278`, spec `6dbcbe6ea2a4`, bevindingen: 1
  - hoog: Als na de eerste beurt en extractie alleen 2026-Q2 ontbreekt, moet de opdracht nog precies één zoekbeurt voor Q2 doen, maar als een tweede handmatige zoekrun na 700 seconden de eerste handmatige run opvolgt en zelf 600 seconden duurt, geeft de gedeelde wachtlimiet van 1200 seconden de extra beurt o…
  - Tegelijk met de controles (item #4129): controles green in 106 s, review in 83 s

#### Acceptatieproeven

- Versie `26e85cb8426e`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-11-30 13:45:17: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
