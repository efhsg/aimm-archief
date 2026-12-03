# Servercontroles: unittests serieel en een rode proef zonder reden in de staart

**Status:** open
**Vastgelegd:** 3 december 2026 (looprun 295 van PromptManager, `31-analyse-pagina-overzicht`)
**Herkomst:** servercontroles van run 295 (items 5190, 5198 en 5205) en metingen op `main` (`8cb2ba7`) in een
wegwerpproject.
**Git-basis bij onderzoek:** `8cb2ba7`

## Symptoom

1. **Een rode proef noemt haar reden niet waar de lus kijkt.** In run 295 faalde `verify-invoerbehoud.sh` twee keer.
   De lus geeft de Supervisor en de bouwer de laatste regels van de uitvoer. Die bestonden uit `docker compose logs`,
   de opruimregels en een logpad dat buiten de container niet leesbaar is. De falende regel (`MISLUKT locator.click …`)
   stond daarvoor. De bouwer schreef: "Het volledige log staat niet op deze machine". Hij zocht ernaar en draaide de
   proef vijf keer lokaal; ~6 van zijn 10 minuten.
2. **Laag 1 draait de unittests na elkaar.** In elke ronde van run 295 kostte `check.sh` 138–148 s, waarvan 101–111 s
   voor 102 unittests. `check.sh` bepaalt zo de duur van de servercontroles.

## Oorzaak

1. `fail()` in `scripts/verify-lib.sh` schrijft na de stapuitvoer eerst `docker compose ps` en alle containerlogs, dan
   de afwijking; `cleanup()` voegt daarna nog het opruimen en `Log: …` toe. De verklarende regel uit de stapuitvoer
   herhaalt niemand aan het eind.
2. `check.sh` (regels 39 en 41) roept `pytest -m "not integration"` aan zonder werkers. `-n auto` werkt niet voor
   unittests: `pytest_xdist_auto_num_workers` in `tests/conftest.py` is van de integratiesuite en weigert buiten een
   testproject.

## Metingen (zelfde vier unittestbestanden als run 295, los van andere controles)

| Unittests | Duur |
|---|---|
| serieel | 66 s |
| `-n 4` | 33 s |
| `-n 8` | 27 s |

Op de server liepen dezelfde tests 101–111 s, doordat laag 1, integratie en verify-scripts tegelijk draaien. De
langste unittest duurt 7,3 s. Integratie (45 tests, vier werkers) duurde los 67 s; drie ketentests kosten elk 13–17 s.

## Gewenst gedrag

1. Een rode proef eindigt met haar afwijking en de regel uit de stapuitvoer die haar verklaart. De containerlogs
   blijven in de uitvoer, maar staan niet meer als laatste. Dit geldt via `verify-lib.sh` voor elk verify-script.
2. `check.sh` draait de geselecteerde unittests parallel met een vast aantal werkers.

## Acceptatie

- `sh scripts/check.sh` slaagt; de unittests in laag 1 draaien met werkers.
- Bij een rode proef noemen de laatste regels van de uitvoer de stap, de afwijking en de verklarende regel. De
  bestaande controle op `AFWIJKING in stap` in `scripts/verify-acceptance-start.sh` blijft slagen.
- Bewijs zijn de servercontroles van deze lus zelf; gereedschap valt niet onder de essentiële tests van
  [testing.md](../../../.claude/rules/testing.md).

## Buiten deze opdracht

Meer werkers of kortere ketentests voor de integratiesuite, en de env-bestanden van wegwerpprojecten in `artifacts/`
(todo, trigger "de volgende wijziging aan `verify-lib.sh`"): die beslist Erwin apart.
