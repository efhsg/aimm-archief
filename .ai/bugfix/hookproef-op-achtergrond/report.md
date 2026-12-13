# Hookproef op de achtergrond: de acceptatie draait een live-proef één keer

**Status:** open
**Methode met bron:** geen rekenwerk. De hook start de omgeving en wacht niet op de proefdata; de proefagent wacht op
het einde van het log. Eén uitvoering per proef, ongeacht de duur.
**Doel:** een live-proef van elke duur draait in de acceptatie precies één keer, zonder afbreken en zonder tweede
uitvoering. Met de ketenproef over de proefset (ongeveer 45 minuten) scheelt dat ongeveer 25 minuten per
acceptatieronde.
**Vereiste kwaliteit:** de [principes](../../../CLAUDE.md#principes),
[codestandaard](../../../.claude/rules/coding-standards.md) en [testing.md](../../../.claude/rules/testing.md).
Hergebruik `.promptmanager/acceptance-start.sh`, de redactie van sleutelwaarden daarin en
`scripts/verify-acceptance-start.sh`. Geen wijziging in PromptManager.
**Vastgelegd:** 13 december 2026, runs 519 en 531.

## Symptoom

- De hook draait het live-script uit de regel onder Acceptatie of Acceptatietest eigenaar met hooguit 1500 s, binnen
  de `timeout 1800` van PromptManager. `scripts/verify-proefset-live.sh --acceptatie` duurt ongeveer 45 minuten en
  wordt altijd afgebroken ("Voorbereiding afgebroken: time-out", in run 519 "Terminated").
- Daarna draait de proefagent hetzelfde script opnieuw. Elke acceptatieronde met de proefset kost zo ongeveer
  25 minuten zonder resultaat.

## Oorzaak

- `acceptance-start.sh` (rond regel 150-200) wacht op het script binnen een vaste tijd en behandelt een time-out als
  omgevingsfout (exit 1). De hook kan vooraf niet weten hoe lang een script duurt.
- PromptManager leest de uitvoer van de hook tot einde-bestand (`ComposeEngine::run`, `stream_get_contents`) onder
  `timeout 1800`. GNU `timeout` signaleert de hele procesgroep. Een achtergrondproces moet dus een eigen sessie hebben
  en mag stdout en stderr van de hook niet openhouden.

## Gewenst gedrag

1. **De hook start de proef en wacht niet.** Na `up --wait` van api en web start de hook het live-script in een eigen
   sessie (`setsid`, stdin, stdout en stderr los van de hook), met dezelfde sleutels en redactie naar
   `artifacts/acceptatie/verify-<naam>-live.log`. Het log begint met "PROEF LOOPT sinds <tijd>" en eindigt met
   "PROEF EINDE exit <n>". De hook geeft meteen `ACCEPTANCE_URL` terug met exit 0. De tijdsrekening voor het script
   (1500 s, reserve, afbreken) vervalt. Zonder live-script blijft de seed zoals nu.
2. **De proef wacht op het einde.** De proefagent leest het log pas na de regel "PROEF EINDE". Bij exit 0 met
   ACCEPTATIEOMGEVING is de omgeving klaar; bij een andere exit meldt de proef die met het log. Komt er binnen de
   staptijd geen eindregel, dan meldt de proef "proef niet afgerond" met de laatste logregel.
3. **De afspraak volgt.** In [workflow.md](../../../.claude/rules/workflow.md#ontwikkelcyclus) wordt "De proef leest
   `artifacts/acceptatie/verify-<naam>-live.log`" aangevuld met "na de regel PROEF EINDE".
4. **Wat Erwin daarna ziet:** bij een opdracht met de proefset staat de acceptatieomgeving binnen enkele minuten klaar,
   en de run wacht na één proefuitvoering op zijn acceptatie.

## Acceptatie

- `sh scripts/verify-acceptance-start.sh` toetst met een nepscript dat langer slaapt dan de verkorte hooktijd
  (`AIMM_ACCEPTATIE_HOOKTIJD`): de hook eindigt binnen die tijd met exit 0 en `ACCEPTANCE_URL`; het nepscript loopt
  door en het log eindigt met "PROEF EINDE exit 0". Een nepscript met exit 1 geeft "PROEF EINDE exit 1". Een sleutel
  in de uitvoer van het nepscript staat als `***` in het log.
- `sh scripts/check.sh` slaagt.
- **Eigenaar:** bij de volgende lus met de proefset is het acceptatie-item binnen enkele minuten na de start van de
  hook klaar, en de proef draait het script niet een tweede keer.

## Beschermde invarianten

- Een opdracht zonder live-script krijgt de seed zoals nu.
- De weigeringen vóór elke Docker-actie (hoofdmap, aimm-dev, onbekend script, vreemd project) blijven.
- Geen sleutelwaarde in het log of de uitvoer van de hook.

## Aannames en risico's

- `.promptmanager/acceptance-start.sh` kan een beschermd bestand van de lus zijn; dan vraagt de lus Erwin om
  akkoord.
- Draait een acceptatie-item opnieuw terwijl een eerdere proef nog loopt, dan zijn er twee proeven op één omgeving.
  De hook stopt daarom een nog lopende proef van dezelfde omgeving voordat hij een nieuwe start.
- De staptijd van de proefagent is 3600 s. Een proef van meer dan een uur meldt "proef niet afgerond".

## Buiten deze opdracht

- PromptManager zelf en de tijdslimiet van 1800 s.
- Een snellere proefset (meer aandelen tegelijk).
