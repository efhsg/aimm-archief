# Eerste analyse: alle weigeringen in één keer

**Doel** — Een eerste analyse of herziening slaagt zodra het model alle gemelde gebreken in één herstelbeurt kan
oplossen, ongeacht hoeveel velden het in de eerste beurt weglaat. De vormcontrole van het rekencontract meldt daarom
alle ontbrekende, overbodige en ongeldige velden van het aannamebestand tegelijk, in plaats van alleen het eerste. Zo
wordt de uitkomst niet langer bepaald door het toevallige aantal weglatingen, en blijven de drie beurten genoeg.

**Vereiste kwaliteit** — De [principes](../../../../CLAUDE.md#principes) en [testing.md](../../../../.claude/rules/testing.md).
De bestaande herstellus (`application/eerste_analyse.py:565`, drie beurten, `prompts/herstel.md`) en de bestaande
vormcontrole `rekeninvoer` met `_object`, `_lees` en `_alternatief` (`analytics/_run_input.py:130-235`). Geen nieuwe
beurt, prompt of controle.

**Aanleiding.** Run 448, Ahold (acceptatie-item 8163): drie controles meldden elk één ander ontbrekend jaarveld,
`scenarios[negatief].jaren[1].sbc_ratio`, dan `…capexratio`, dan `scenarios[basis].jaren[1].ebitmarge`; daarna was de
laatste beurt op. Run 452, ASML: mislukt op `scenarios[basis].jaren[1].capexratio ontbreekt`. Dezelfde code slaagde
eerder op hetzelfde snapshot. `_object` stopt bij het eerste ontbrekende veld (`_run_input.py:149`), dus de herstelbeurt
ziet steeds één gebrek; met drie of meer weglatingen mislukt de analyse altijd.

## Resultaat

1. **Alle vormfouten samen.** `rekeninvoer` loopt het hele bestand door en meldt elk ontbrekend veld, elk veld dat geen
   invoerveld is en elke ongeldige waarde, met haar pad, in één `ValueError`, één fout per regel en in de volgorde van
   het bestand. Bij een verkeerd type stopt de controle op dat pad. Een alternatief zonder volledige vorm blijft één fout.
   Zonder fouten verandert niets. *Tijdens een lopende bijstelbeurt noemt de bestaande voortgang van een eerste analyse
   alle gebreken van die controle, en de herstelbeurt krijgt ze samen als `weigeringen`.*

## Buiten deze opdracht

De andere controles in `los_op` en `_vul_in`, die hun eigen volgorde houden; de prompt (welke velden het model zelf
levert); het aantal beurten; een JSON-schema voor de modeluitvoer; een voortgangsweergave voor afgeronde analyses (de
voortgang bestaat alleen tijdens de uitvoering); de proefopzet van het live-script.

## Meetbare acceptatie

- Per regel één normaal en één faalgeval: een aannamebestand zonder `capexratio` en `ebitmarge` in twee scenariojaren
  en met één onbekend veld in een van die jaren geeft één fout die elk van die paden noemt. Een geldig bestand geeft
  dezelfde `Invoer` als nu.
- De bestaande tests van analyses, varianten en herzieningen slagen ongewijzigd, waaronder die waarin de herstelbeurt
  de vormfout als `weigeringen` krijgt (`backend/tests/test_eerste_analyse.py`).
- `sh scripts/check.sh` slaagt, net als de integratietests die `sh scripts/verify-select.sh main` noemt.

## Beoordeelbare acceptatie

Erwin ziet een eerste analyse die klaar is.

## Beschermde invarianten

- Bestaande runs, varianten en hun invoer blijven gelijk; een geldig bestand leest als nu.
- Geen HTTP of LLM binnen een open transactie.

## Acceptatietest eigenaar

`sh scripts/verify-kwartaalopening-uit-kwartaalbericht-live.sh --acceptatie`. Erwin opent de eerste analyse van ASML
uit het log en ziet een afgeronde analyse. De voortgang tijdens een bijstelbeurt is in deze proef niet te zien, want de
analyse loopt af voordat de webcontainer start; de meetbare acceptatie dekt die.
