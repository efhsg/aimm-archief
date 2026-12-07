# Rekenpunten rekenen alleen wat ze lezen

**Doel** — Een zoek- of rasterpunt van de analyse rekent alleen wat het leest. Uitkomsten blijven identiek; elke
analyse en elke test die een analyse doorrekent, wordt daardoor sneller. Dat geldt voor elk aandeel.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en de
[codestandaard](../../../../.claude/rules/coding-standards.md). Bestaande mechanismen: `weeg` en `bereken` in
`backend/src/aimm/analytics/api.py`, `_scenarios` en `_bereken_scenario` daarin, `weeg_scenarios` in `returns.py`,
`raster` in `sensitivity.py` en `broncontrole` in `broncontrole.py`. Er komt geen tweede rekenpad: het volledige en
het lichte pad delen dezelfde functies. Geen nieuwe controle of test. Specreview 293 review_1 verwerkt.

**Aanleiding.** Meting op `main` (`a9760eb9`), 7 december 2026. De servercontroles duren per ronde ongeveer twee
minuten; de eerste-analysetests nemen 46% van de integratietijd. Per run rekent de analyse het scenariomodel ongeveer
1.200 keer door:
- **Broncontrole:** 222 aanroepen van `weeg`, elk ongeveer 18 ms. `weeg` rekent per scenario ook het
  langetermijnrendement, de invariantiecontroles en de omslagmultiple. De modelzone (`beslis`) leest alleen de
  gewogen koopgrens, IRR, verkoop en dividenden.
- **Gevoeligheidsraster:** elke cel (25) roept de volledige `bereken` aan, inclusief stresstoets, P/FCFE-toets,
  omslag-kₑ en omgekeerde toets. De cel leest alleen de gewogen IRR, de modelzone en `cash_fcfe` van het eerste jaar
  van het basisscenario.

Met beide punten licht (prototype, niet bewaard) gingen drie zware tests van 20,6 naar 14,4 s, met dezelfde uitkomst.

## Resultaat

1. **Licht scenario voor de zone, als eigen smal type.** Het lichte pad levert per scenario een smal, getypeerd
   object met alleen wat de weging en de rastercel lezen: nu `rol`, `gewicht`, `jaren`, `gekozen_verkoop` en
   `koopgrens`. Het slaat de rest over, zoals de scenario-IRR, het langetermijnrendement, de invariantiecontroles en
   de omslagmultiple. Wat het wel rekent, rekent het met dezelfde functies als het volledige pad. `weeg_scenarios` en
   de rastercel vragen alleen dat smalle type (een `Protocol`); `Scenariouitvoer` voldoet er vanzelf aan, dus
   `bereken` blijft ongewijzigd. Leest een lezer later een veld dat het smalle type niet heeft, dan faalt mypy.
2. **Broncontrole** gebruikt `weeg` al en profiteert zonder wijziging.
3. **Gevoeligheidsraster via het lichte pad.** Eén publieke functie in `api.py` levert de lichte scenario's en hun
   weging voor een gegeven `verkoopmultiple_factor`; `weeg` gebruikt dezelfde functie met factor 1. Elke cel van
   `raster` gebruikt haar en bevat dezelfde velden en waarden als nu. Het argument `rekenversie` van `raster` vervalt,
   ook in de aanroep in `bereken_run`. De importgrenzen veranderen niet.
4. **Gevoeligheden per variant** (`_gevoeligheden` in `run_output.py`) lezen alleen IRR en zone en gebruiken dezelfde
   functie in plaats van de volledige `bereken`.
5. **Wat Erwin ziet.** In een analyse dezelfde getallen, zone, broncontrole en raster als nu. De servercontroles van
   de volgende runs worden sneller; deze run is daarvoor geen maat.

## Meetbare acceptatie

- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.
- De tests met vaste referentiewaarden slagen ongewijzigd: `test_ahold_omslagafstanden_volgen_de_v8_referentie`
  (`backend/tests/test_broncontrole.py`) en `test_raster_midden_en_volledige_kostenvariant`
  (`backend/tests/test_sensitivity.py`). Geen test verandert.

## Beoordeelbare acceptatie

Er is één rekenpad, geen kopie; het smalle type maakt zichtbaar wat de zone nodig heeft. Een lezer ziet bij `weeg`, `raster` en `_gevoeligheden` waarom licht
volstaat.

## Beschermde invarianten

- `CALCULATION_VERSION` blijft 13; elke opgeslagen uitvoer en `aimm analyse herhaal` geven dezelfde waarden.
- De volledige `bereken` en alles wat een analyse opslaat of toont, blijven gelijk. Een licht scenario verlaat de
  weging en de rastercel nooit; het contract `Scenariouitvoer` blijft gelijk. Welke velden het smalle type heeft,
  volgt uit wat zijn lezers lezen, niet uit een lijst.
- Geen migratie, geen nieuw scherm, geen wijziging aan de catalogus.

## Buiten deze opdracht

- De IRR-bisectie tot op 34 cijfers (ongeveer 15% extra, maar met andere uitkomsten voorbij het twaalfde cijfer en een
  nieuwe rekenversie).
- De stapgrootte van de broncontrole (0,01 pp); dat is een keuze in de methode.
- De gelijktijdige belasting in de lus en het vaste deel van `check.sh`.

## Acceptatietest eigenaar

`sh scripts/verify-ahold-keten-live.sh --acceptatie`
De bouw zet de map `49-rekenpunten-alleen-wat-ze-lezen` bij de stappen `raster` en `broncontrole` in de stappentabel
van dat script; beide herhalen hun run met "0 verschillen" en toetsen raster en broncontrole in API en PDF. Erwin
opent **Ahold → Analyse** in de acceptatieomgeving en ziet het gevoeligheidsraster en de eerste broncontrole gevuld, met
dezelfde opbouw als voorheen.
