# Lichtere verify — voldoende zekerheid met zo weinig mogelijk werk

**Status:** op 11 november 2026 aangescherpt na triage, KISS-richting en de zespuntencontrole.
**Doel:** verlaag de verificatielast met behoud van controles op relevante bouwrisico's.
De invulling is technisch gekozen binnen die richting; de implementatie is nog niet uitgevoerd.

## Aanleiding

Eerdere bouwlussen herhaalden zware verify-scripts binnen dezelfde ronde. Ook een
route- of clientwijziging selecteert nu de volledige fase-1-proef `verify-1b`.
Dat combineert browsercontrole met installatie-, rollen-, rotatie- en herstelproeven.
Backendtests voeren de browserclient niet uit; de volledige installatieproef is
voor een clientwijziging evenmin nodig. Behoud de bestaande smoketest en de korte
controle op een onbereikbare API en herstel.

Bronnen: [testbeleid](../../../.claude/rules/testing.md),
[werkwijze](../../../.claude/rules/workflow.md#lus-van-promptmanager) en
[review en triage](../../../artifacts/triage-lichtere-verify-20261111/triage.md).

## Resultaat

1. **Kleine browserproef.** Voeg `scripts/verify-browser.sh` toe volgens het bestaande
   patroon van `verify-f2.1.sh`: eigen wegwerpproject via `verify-lib.sh`, broncontrole
   vóór en na, alleen de benodigde images `db`, `api`, `web`, `e2e` bouwen met cache,
   migreren, seeden, API/web starten en de bestaande `frontend/tests/smoke.spec.ts`
   eenmaal uitvoeren. Die controleert echte toegang, cookie, lezen, schrijven,
   invoerfouten, herladen en vergrendelen, plus de bestaande documentlezerproef.
   Gebruik de bestaande test ongewijzigd. Stop daarna de API en controleer met het
   bestaande `scripts/browser-state.mjs` de melding "De API is niet bereikbaar" en
   "Opnieuw proberen", zonder kale HTTP 500. Start de API weer, ontgrendel en lees
   de zojuist opgeslagen naam terug. Gebruik daarvoor dezelfde bestaande helper.
   Herhaal geen laag 1, integratiesuite of overige fase-1-proeven. De gedeelde
   bibliotheek verzorgt log en opruimen, ook bij een afwijking in deze faal-/herstelproef.
2. **Gerichte selectie.** `scripts/verify-select.sh` blijft de enige koppeling.
   `application/http.py` en `frontend/src/lib/api-client.ts` selecteren de kleine
   browserproef in plaats van `verify-1b`; backendwijzigingen blijven ook `test`
   selecteren. `compose.yaml`, `docker/*` en `application/auth.py` behouden `verify-1b`.
   Als beide browserproeven geselecteerd zijn, volstaat `verify-1b` voor dezelfde
   browsercontroles. Uitzondering: bij wijzigingen aan `scripts/verify-browser.sh`
   of `scripts/verify-lib.sh` draait ook `verify-browser`, zodat zijn eigen aansturing
   wordt gecontroleerd. Elk niet-live verify-script behoudt een koppeling buiten `scripts/`.
   Vervang voor `verify-f2.6` het patroon `backend/src/aimm/evidence/*` door de
   bronbestanden van de EODHD-import en het lokale leespad. Gedeelde bestanden zoals
   `evidence/adapters/postgres.py`, `evidence/api.py` en `evidence/normalization.py`
   blijven selecteren, ook bij een zoekwijziging. Daar ontstaat geen selectiewinst.
   Adapters buiten de keten, zoals `esef.py`, `files.py`, `pdf_text.py` en `web.py`,
   selecteren `verify-f2.6` niet meer; backendtests blijven van toepassing.
   Behoud de bestaande diffmodus en `--check`; voeg geen nieuwe selectieoptie toe.
   Elk geselecteerd commando verschijnt eenmaal, in de bestaande uitvoervolgorde.
3. **Herstelcontrole op één plek.** Verplaats stap 4 uit `verify-f2.6` naar
   `verify-backup`: back-up, nieuwe EODHD-revisie met vier prijswaarnemingen, herstel
   naar de eerdere dataset met drie, vergelijking van de gelezen data vóór en na
   en geen leveranciersrequests bij lokaal lezen met geblokkeerde leverancier.
   Verwijder uit `verify-f2.6` ook de ongebruikte build/start van de back-updienst,
   de bijbehorende wachtfunctie en aanroepen; pas de logopvraging aan op de overgebleven
   diensten. Behoud de controles op import, lokaal lezen en geheimen. De controle op
   EODHD-sleutels in back-uplogs verhuist mee naar `verify-backup`.
4. **Eén doorloop per ronde.** Leg in [testing](../../../.claude/rules/testing.md#welke-controles-bij-welke-wijziging)
   vast: geselecteerde verify-scripts draaien na de laatste commit van de ronde op
   een schone, tijdens de proef ongewijzigde bron. Na herstel herhaal je het gefaalde
   script en de verify-scripts die de herstel-diff selecteert. Eerder geslaagd bewijs
   blijft geldig voor ongewijzigde delen. Laag 1 per commit en de servercontroles
   van de lus blijven volgens de bestaande regels gelden. Pas de beschrijving in
   de README en de kop van `verify-select.sh` hierop aan.

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0, inclusief `verify-select.sh --check`.
   In de lus draait de server dit volgens het bestaande contract.
2. Toon de selectie met de bestaande `sh scripts/verify-select.sh` op gecontroleerde
   Git-diffs met de onderstaande paden, elk met exit 0. Gebruik hiervoor een tijdelijke
   Git-fixture onder `artifacts/`; laat de branchcode ongemoeid en bewaar de uitvoer.
   Verwacht per diff:
   - `backend/src/aimm/application/http.py`: laag 1, `test`, `verify-browser`; geen `verify-1b`;
   - `frontend/src/lib/api-client.ts`: laag 1 en `verify-browser`; geen `verify-1b`;
   - `compose.yaml`: `verify-1b` en `verify-deploy`;
   - `backend/src/aimm/application/auth.py`: `verify-1b`;
   - client en auth samen: `verify-1b`, zonder extra `verify-browser`;
   - `scripts/verify-browser.sh` en auth samen: beide browserproeven;
   - `backend/src/aimm/evidence/adapters/esef.py`: geen `verify-f2.6`;
   - `backend/src/aimm/evidence/adapters/eodhd.py`: wel `verify-f2.6`;
   - `backend/src/aimm/evidence/adapters/postgres.py`: nog steeds `verify-f2.6`;
   - `scripts/verify-lib.sh`: alle niet-live verify-scripts, inclusief `verify-browser`,
     en de tonende `verify-cleanup`.
   Geen dubbele commando's of live-scripts; de bestaande optieafhandeling blijft gelden.
3. `sh scripts/verify-browser.sh` eindigt met exit 0 en één geslaagde bestaande
   smoketest én de geslaagde API-faal-/herstelproef uit Resultaat 1. Het log toont
   beide uitkomsten en de bronversie; het eigen wegwerpproject is opgeruimd.
   Een mislukte browserproef geeft een niet-nul exitstatus en ruimt eveneens op,
   volgens het bestaande patroon van `verify-lib.sh`.
4. `sh scripts/verify-f2.6.sh` en `sh scripts/verify-backup.sh` eindigen met exit 0.
   Het eerste log bevat geen back-upstap, build/start van de back-updienst of wachten
   op back-upjobs; het tweede bewijst de volledige verplaatste controle uit Resultaat 3.

## Beoordeelbare acceptatie

- De selectie volgt aantoonbaar de betrokken keten; de proeven gebruiken de bestaande diffmodus.
- Het verslag noemt de uitgevoerde controles, duur en logpaden. Gebruik beschikbaar
  vergelijkbaar bewijs voor een voor/na-vergelijking; claim alleen gemeten tijdwinst.
- De herstelregel werkt voor beide gevallen: A slaagt, B faalt, herstel raakt alleen B
  (A blijft geldig); herstel raakt `verify-lib.sh` (alle toepasselijke scripts opnieuw).
- De kleine browserproef hergebruikt de bestaande smoketest en browserhelper zonder tweede testsuite.

## Beschermde invarianten

- `scripts/check.sh`, `scripts/release.sh`, `scripts/deploy.sh`, `.ai/loop.json` en
  `scripts/verify-1b.sh` blijven ongewijzigd.
- Wegwerpprojecten blijven geïsoleerd; `aimm-dev` en echte leveranciers worden niet gebruikt.
- Geen bestaande controle verdwijnt: de volledige fase-1-proef blijft beschikbaar,
  de browserproef blijft bij route-/clientwijzigingen en de herstelcontrole verhuist.
- De selector kiest nooit live-scripts. Het bestaande testbeleid blijft leidend.

## Acceptatietest eigenaar

1. Open het bouwverslag van deze lus in PromptManager. Beoordeel de geselecteerde
   doorlopen en hun duur naast het bewijs voor browser- en herstelgedrag. Verwacht:
   minder herhaling en gerichte controles, met behouden dekking van de beschreven
   risico's. Gebruik het al verzamelde bewijs uit Meetbare acceptatie.

## Buiten deze opdracht

Gedeelde wegwerpprojecten, functieanalyse voor selectie, opsplitsing van productcode
en een nieuwe `--paths`-optie. Selectieproeven gebruiken de bestaande Git-invoer.
