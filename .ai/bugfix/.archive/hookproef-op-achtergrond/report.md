# Hookproef op de achtergrond: de acceptatie draait een live-proef één keer

**Status:** open
**Doel:** een live-proef van elke duur draait in de acceptatie precies één keer, zonder afbreken en zonder tweede
uitvoering. Met de ketenproef over de proefset (ongeveer 45 minuten) scheelt dat ongeveer 25 minuten per
acceptatieronde.
**Vereiste kwaliteit:** de [principes](../../../../CLAUDE.md#principes),
[codestandaard](../../../../.claude/rules/coding-standards.md) en [testing.md](../../../../.claude/rules/testing.md).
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
   `artifacts/acceptatie/verify-<naam>-live.log`. Het log begint met "PROEF LOOPT sinds <tijd>". Na het script doet
   het achtergrondproces de bestaande herstart (na een afkeuring `migrate`, daarna `up -d --wait --no-recreate api
   web`) en schrijft daarna als laatste regel "PROEF EINDE exit <n>"; een mislukte herstart geeft een exit ≠ 0 in die
   regel. Loopt er nog een proef van dezelfde omgeving, dan stopt de hook die eerst, zodat het log precies één PROEF
   LOOPT en één PROEF EINDE heeft. De hook geeft meteen `ACCEPTANCE_URL` terug met exit 0. De tijdsrekening voor het
   script (1500 s, reserve, afbreken, `AIMM_ACCEPTATIE_HOOKTIJD`, `AIMM_ACCEPTATIE_SCRIPTTIJD`) vervalt. Zonder
   live-script blijft de seed zoals nu.
2. **De proef draait het script niet zelf.** In [workflow.md](../../../../.claude/rules/workflow.md#ontwikkelcyclus) wordt
   "De proef leest `artifacts/acceptatie/verify-<naam>-live.log`" vervangen door: "Voor live-data draait de proef het
   script niet zelf; zij wacht op de regel PROEF EINDE in `artifacts/acceptatie/verify-<naam>-live.log`, hooguit
   55 minuten, en meldt anders 'proef niet afgerond' met de laatste logregel." De zin over wat de proef draait
   (regel 25-26) noemt dan het wachten in plaats van uitvoeren. De tekenlimiet van de regels blijft gehaald.
3. **Wat Erwin daarna ziet:** de hook eindigt binnen 5 minuten met `ACCEPTANCE_URL`; na PROEF EINDE staat er voor de
   run precies één `artifacts/verify-<naam>-live-*.log`, en de run wacht op zijn acceptatie.

## Acceptatie

- `sh scripts/verify-acceptance-start.sh` toetst met nepscripts:
  - een nepscript dat 600 s slaapt: de hook eindigt binnen 60 s met exit 0 en `ACCEPTANCE_URL`; het log eindigt
    daarna met "PROEF EINDE exit 0";
  - een nepscript met exit 1: `migrate` en `up api web` staan in het log vóór "PROEF EINDE exit 1";
  - een tweede hookaanroep terwijl het eerste nepscript nog slaapt: het eerste stopt; het log bevat precies één PROEF
    LOOPT en één PROEF EINDE, van de tweede proef;
  - een sleutel in de uitvoer van het nepscript staat als `***` in het log.

  De time-outtoetsen van de oude tijdsrekening vervallen.
- `sh scripts/check.sh` slaagt.
- **Eigenaar:** bij de volgende lus met de proefset eindigt de hook binnen 5 minuten en staat er na PROEF EINDE één
  proeflog voor de run.

## Beschermde invarianten

- Een opdracht zonder live-script krijgt de seed zoals nu.
- De weigeringen vóór elke Docker-actie (hoofdmap, aimm-dev, onbekend script, vreemd project) blijven.
- Geen sleutelwaarde in het log of de uitvoer van de hook.

## Aannames en risico's

- Een proef van meer dan 55 minuten meldt "proef niet afgerond"; de staptijd van de proefagent is 3600 s.

## Buiten deze opdracht

- PromptManager zelf en de tijdslimiet van 1800 s.
- Een snellere proefset (meer aandelen tegelijk).

## Reparatie

- **Oorzaak:** `.promptmanager/acceptance-start.sh` draaide het live-script in de voorgrond onder een vaste
  scripttijd (hooguit 1500 s) en behandelde een time-out als omgevingsfout. Een proef van 45 minuten werd zo altijd
  afgebroken, waarna de proefagent hem opnieuw draaide.
- **Wijziging:** na `up --wait` van api en web start de hook het script met `setsid sh -c` in een eigen sessie, met
  stdin, stdout en stderr op `/dev/null`, en geeft meteen `ACCEPTANCE_URL` met exit 0. Het achtergrondproces schrijft
  `PROEF LOOPT sinds <tijd>`, de uitvoer door de bestaande redactie, daarna de bestaande herstart (na een afkeuring
  `migrate`, dan `up -d --wait --no-recreate api web`, beide als regel `Herstart: …` in het log) en als laatste
  `PROEF EINDE exit <n>`. Exit 0 zonder `ACCEPTATIEOMGEVING` of een mislukte herstart geeft exit 1 in die regel. Het
  sessienummer staat in `artifacts/acceptatie/verify-<naam>-live.pid`; een volgende hookaanroep stopt die sessie
  (TERM, na hooguit 10 s KILL) vóór het nieuwe log. AIMM_API_KEY gaat alleen voor de redactie mee en wordt vóór het
  script verwijderd. De tijdsrekening (1500 s, reserve, `AIMM_ACCEPTATIE_HOOKTIJD`, `AIMM_ACCEPTATIE_SCRIPTTIJD`) en
  exit 3 zijn weg; de seed zonder live-script en de weigeringen vóór Docker zijn ongewijzigd.
- **Gevonden onderweg:** `mawk` (de awk op de runner) leest een pijp per blok, zodat het log van een lopende proef pas
  aan het eind vulde. De redactie draait daarom bij mawk met `-W interactive`; de laatste logregel is dan actueel,
  wat de proefagent bij "proef niet afgerond" meldt.
- **Regels:** [workflow.md](../../../../.claude/rules/workflow.md#ontwikkelcyclus) neemt de zin over het wachten op
  PROEF EINDE letterlijk over en noemt het wachten in de zin over de proef. Om onder 8.000 tekens te blijven (nu
  7.996) zijn vier zinnen ingekort zonder andere betekenis. README beschrijft de achtergrondstart.
- **Bewijs:** `scripts/verify-acceptance-start.sh` laat elke hookaanroep binnen 60 s eindigen en wacht daarna op PROEF
  EINDE. Nieuwe toetsen: een nepscript van 600 s laat de hook binnen 60 s eindigen; een tweede aanroep stopt de eerste
  sessie (geen levend proces meer) en het log heeft precies één PROEF LOOPT en één PROEF EINDE, van de tweede proef,
  met `PROEF EINDE exit 0`; een nepscript met exit 1 heeft `Herstart: …migrate` en `Herstart: …up` direct vóór
  `PROEF EINDE exit 1`; sleutels in stdout en stderr staan als `***` in het log. De proef van 600 s zelf wordt niet
  uitgewacht; exit 0 aan het eind is getoond op de tweede, korte proef. De time-outtoetsen zijn weg. Zonder de fix
  faalt de 600-s-toets (de oude hook wacht op het script). Run: `sh scripts/verify-acceptance-start.sh`, exit 0,
  `VERIFICATIE GESLAAGD`, 30 stappen.

### Herstelronde R1

- **R1-F1 (één log met PROEF LOOPT en PROEF EINDE):** `verify-proefset-live.sh` en
  `verify-dataset-voor-elk-aandeel-live.sh` schreven met `--acceptatie` bij afsluiten hun eigen log over
  `artifacts/acceptatie/verify-<naam>-live.log` (EXIT-trap `bewaar_acceptatielog`, `mv`). Daardoor verdween PROEF LOOPT.
  Die tweede route is weg; het log komt alleen nog van de hook. De trap redigeerde ook het contactadres, dus de
  redactie van de hook vervangt nu ook `AIMM_CONTACT` uit de .env door `***`. Net als AIMM_API_KEY gaat het alleen
  naar de redactie, niet naar het script. Geen ander script schrijft nog naar dat pad.
- **R1-F2 (stoppen vóór de omgeving wijzigt):** de hook stopt een lopende proef nu na de weigeringen en vóór
  `docker compose build`, ook bij een seed. Het pidbestand is vast: `artifacts/acceptatie/proef.pid`, één proef per
  worktree.
- **R1-F3 (proef van 600 s uitgewacht):** de toets start een eerste proef van 600 s en daarna een tweede. De tweede
  aanroep moet `Vorige proef gestopt` tonen vóór de nagebootste `Compose-build`, en de eerste sessie mag niet meer
  leven. Daarna slaapt de tweede proef echt 600 s. Intussen lopen de weigeringstoetsen; die laten haar staan. Aan het
  eind wacht de toets tot PROEF EINDE (hooguit 660 s). Het log moet dan precies één PROEF LOOPT en één PROEF EINDE
  hebben, eindigen met `PROEF EINDE exit 0` en alleen uitvoer van de tweede proef bevatten. De toets met exit 1 en
  `expect_no_secrets` controleren nu ook het contactadres. De verificatie duurt daardoor ongeveer 11 minuten.

<!-- promptmanager-loop-run-trace run=536 -->
### Runspoor looprun #536

Dit runspoor vat het opgeslagen bewijs van looprun #536 in PromptManager samen. Het detailbewijs staat bij die run in PromptManager, met het runnummer als sleutel, voor zover bewaard en toegankelijk. Het spoor bevat geen controlelogs, prompts of streamuitvoer, bevat geen nieuw AI-oordeel en beoordeelt of wijzigt eerdere tekst in dit verslag niet.

#### Run

- Runnummer: 536
- Keten: `Bugfix`
- Branch: `delivery/run-536-hookproef-op-achtergrond` (bronbranch `main`)
- Gecontroleerde versie van de geaccepteerde release: inhoud `2d13f1b1912d`, spec `8716197e27ac`

#### Release

- Releasecommit: `f4edc2476d08`
- Mergecommit: `8cd3f7c86562`
- Gedeployde commit: `8cd3f7c86562`
- Back-upverwijzing: `[pad weggelaten] (hostpad van de Docker Engine)`
- Eerdere releases, afwijzingen en terugdraaiingen in deze run: geen

#### Controles

- Testdienst gedraaid: `sh scripts/check.sh`, `sh scripts/verify-compose-setup.sh`, `sh scripts/verify-acceptance-start.sh`
- Testdienst hergebruikt van item #9239 (basis `489fd8bdf9b0`): geen
- Opdracht `sh scripts/check.sh 489fd8bdf9b0de04a1e9e6e6eab9a61562e0b5c8`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `2d13f1b1912d`, spec `8716197e27ac`
- Opdracht `sh scripts/verify-compose-setup.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `2d13f1b1912d`, spec `8716197e27ac`
- Opdracht `sh scripts/verify-acceptance-start.sh`: uitkomst green, exitstatus 0, gecontroleerde versie inhoud `2d13f1b1912d`, spec `8716197e27ac`
- Eerdere controlerondes: 1

#### Hoofdbranch

- Hoofdbranch `2abcc05fa2a4` samengevoegd vóór de review: merge `489fd8bdf9b0`
- Controles op het samengevoegde resultaat (item #9239): uitkomst green

#### Reviews

- Reviewronde 1: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel FAIL, score 5, gecontroleerde versie inhoud `6dbe4bc7a605`, spec `8716197e27ac`, bevindingen: 3
  - hoog: De echte proefset vervangt bij afsluiten via haar EXIT-trap het acceptatielog door haar eigen log, waardoor de door de hook geschreven PROEF LOOPT verdwijnt en het vereiste log met precies één begin- en eindregel ontbreekt.
  - hoog: Een tweede hookaanroep bouwt, migreert en start de gedeelde omgeving voordat zij de vorige proef stopt, terwijl die proef via scripts/verify-live-lib.sh zelf de omgeving leegt en opbouwt, waardoor beide tegelijk dezelfde containers kunnen wijzigen en de tweede aanroep al vóór het stoppen kan misluk…
  - hoog: De voorgeschreven toets op succesvolle voltooiing van een proef van 600 seconden ontbreekt doordat de tweede aanroep die proef afbreekt en alleen de proef van twee seconden op PROEF EINDE exit 0 controleert, zodat voortijdig afbreken van langdurige proeven onopgemerkt kan blijven.
  - Tegelijk met de controles (item #9239): controles green in 39 s, review in 31 s
- Reviewronde 2: rol `Bugfix: Review`, provider `codex`, model aangevraagd `gpt-6.3-astra`, uitgevoerd gpt-6.3-astra, oordeel PASS, score 9, gecontroleerde versie inhoud `2d13f1b1912d`, spec `8716197e27ac`, bevindingen: geen bevindingen
  - Tegelijk met de controles (item #9248): controles green in 638 s, review in 25 s

#### Acceptatieproeven

- Versie `f4edc2476d08`: ONVOLLEDIG

#### Eigenaarsbesluiten

- 2026-12-13 19:29:33: release geaccepteerd

Onveilig detail, zoals een geheime waarde of een absoluut lokaal pad, is weggelaten.
