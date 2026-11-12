# Lichtere verify — voldoende zekerheid met zo weinig mogelijk werk

**Status:** op 12 november 2026 versoberd: de EODHD-controle gebruikt de bestaande back-up- en hersteldoorloop. Browsertrigger LV2-08 blijft in scope.
**Doel:** verlaag de verificatielast met behoud van controles op relevante bouwrisico's.
De invulling is technisch gekozen binnen die richting; de implementatie is nog niet uitgevoerd.

## Aanleiding

Eerdere bouwlussen herhaalden zware verify-scripts binnen dezelfde ronde. Ook een
route- of clientwijziging selecteert nu de volledige fase-1-proef `verify-1b`.
Dat combineert browsercontrole met installatie-, rollen-, rotatie- en herstelproeven.
Backendtests voeren de browserclient niet uit; de volledige installatieproef is
voor een clientwijziging evenmin nodig. Behoud de bestaande smoketest en de korte
controle op een onbereikbare API en herstel.

Bronnen: [testbeleid](../../../../.claude/rules/testing.md),
[werkwijze](../../../../.claude/rules/workflow.md#lus-van-promptmanager) en
[review en triage](../../../../artifacts/triage-lichtere-verify-20261111/triage.md) en
[triage van review 2](../../../../artifacts/triage-lichtere-verify-review2-20261111/triage.md).

## Strategische richting

Erwin geeft deze verbetering nu prioriteit, vóór verdere dossieropbouw.
Dit onderhoud aan het fundament past binnen de lopende fase 2; MVP-scope en fasevolgorde blijven gelijk.
Minder wachttijd voor Erwin en de bouwagent moet ruimte vrijmaken voor dossieropbouw en financiële analyse.
Application, Securities, Evidence en Backups dragen de gecontroleerde paden; modulegrenzen en dossiergegevens blijven gelijk.
De MOAT-bijdrage is indirect: bruikbare bediening en herstel beschermen opgeslagen bronhistorie, zonder nieuwe beleggingshistorie toe te voegen.
**Aanname:** de nog ongemeten tijdwinst rechtvaardigt het extra script; Beoordeelbare acceptatie scheidt beide hefbomen zonder extra meettraject.
**Aanname:** de selectie behoudt voldoende zekerheid; Meetbare acceptatie moet dit aantonen.
Risico's zijn gemiste controles en extra onderhoud; Resultaat en Buiten deze opdracht begrenzen deze.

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
   Voeg de regel `frontend/tests/* verify-browser` toe: een wijziging aan een
   browsertest of bijbehorende helper selecteert eveneens de kleine browserproef.
   Als beide browserproeven geselecteerd zijn, volstaat `verify-1b` voor dezelfde
   browsercontroles. Uitzondering: bij wijzigingen aan `scripts/verify-browser.sh`
   of `scripts/verify-lib.sh` draait ook `verify-browser`, zodat zijn eigen aansturing
   wordt gecontroleerd. Elk niet-live verify-script behoudt een koppeling buiten `scripts/`.
   Vervang voor `verify-f2.6` het patroon `backend/src/aimm/evidence/*` door precies
   deze vijf paden onder `backend/src/aimm/evidence/`: `adapters/eodhd.py`,
   `adapters/postgres.py`, `api.py`, `normalization.py` en `contracts.py`.
   Ook wijzigingen aan andere functies in deze gedeelde bestanden selecteren de proef;
   daar ontstaat geen selectiewinst. Alle overige Evidence-bestanden selecteren alleen
   `test`, waaronder `catalog.py`, `completeness.py`, `html_text.py` en de overige
   adapters. Nieuwe Evidence-bestanden selecteren evenmin automatisch `verify-f2.6`;
   uitbreiding van die koppeling vereist een expliciete regel.
   Behoud de bestaande diffmodus en `--check`; voeg geen nieuwe selectieoptie toe.
   Elk geselecteerd commando verschijnt eenmaal. Behoud de bestaande doelvolgorde;
   plaats het nieuwe doel `verify-browser` na `verify-f2.6` en vóór `verify-cleanup`.
3. **Herstelcontrole op één plek.** Integreer de EODHD-controle uit stap 4 van
   `verify-f2.6` in de bestaande stap "Herstel via het beheermenu, met eerst een
   back-up van de huidige stand" van `verify-backup`. Leg vóór de bestaande back-up
   de dataset met drie prijswaarnemingen en de gelezen referentie vast. Importeer
   daarna de nieuwe EODHD-revisie met vier prijswaarnemingen. Gebruik dezelfde
   gekozen back-up en dezelfde herstelactie via het beheermenu. Controleer daarna
   de drie oorspronkelijke prijswaarnemingen, gelijke gelezen data en nul extra
   leveranciersrequests bij lokaal lezen met geblokkeerde leverancier.
   Voeg hiervoor geen aparte back-up- of herstelaanvraag toe. Behoud alle bestaande
   controles van die stap, inclusief de herstelde naam en de back-up van vóór herstel.
   Verwijder uit `verify-f2.6` ook de ongebruikte build/start van de back-updienst,
   de bijbehorende wachtfunctie en aanroepen; pas de logopvraging aan op de overgebleven
   diensten. Behoud de controles op import, lokaal lezen en geheimen. De controle op
   EODHD-sleutels in back-uplogs verhuist mee naar `verify-backup`.
   Een Evidence-wijziging selecteert voortaan niet de EODHD-herstelcontrole: herstel
   gebruikt een volledige databasedump en valt onder de triggers van `verify-backup`.
   De zelfstandige controle op lokaal lezen met geblokkeerde leverancier blijft in
   `verify-f2.6`. De gebruikte helpers blijven in beide scripts genoemd, zodat een
   wijziging aan `scripts/eodhd-fake.mjs` beide proeven selecteert.
4. **Eén doorloop per ronde.** Vervang de bestaande bullet over de herstel-diff in
   [testing](../../../../.claude/rules/testing.md#welke-controles-bij-welke-wijziging);
   voeg geen tweede herstelregel toe. Behoud daarin het vastleggen van de startcommit
   en de selectie op de herstel-diff. Voeg toe: geselecteerde verify-scripts draaien
   eenmaal na de laatste commit van de ronde; na herstel draaien het gefaalde script
   plus de selectie op de herstel-diff. Eerder geslaagd bewijs blijft geldig voor
   ongewijzigde delen. De bestaande broncontrole bewaakt de schone, stabiele bron;
   laag 1 per commit en servercontroles blijven volgens de bestaande regels gelden.
   Voeg in de README de tabelregel voor `verify-browser.sh` toe en verplaats daar
   de EODHD-herstelvermelding van `verify-f2.6` naar `verify-backup`. Beschrijf in de
   kop van `verify-select.sh` de onderdrukking en uitzondering bij beide browserproeven.
5. **`verify-f2.6` alleen wat pytest niet dekt.** Toegevoegd op 12 november 2026 op
   verzoek van Erwin, in dezelfde branch. Verwijder uit `verify-f2.6` de stappen die
   `backend/tests/test_evidence_integration.py` al dekt: de herhaalde import
   (`test_equal_payload_registers_a_check_without_new_facts`), de ongeldige levering
   (`test_failed_import_keeps_the_last_valid_dataset_current`), en de geblokkeerde
   import met herhaald lezen (`test_reading_company_data_makes_no_provider_requests`).
   Ook de weigering zonder sleutel gaat eruit; `test_security_search.py` dekt die bij
   het laden van de instellingen. Behoud de import van de vier datasets via de CLI in
   de echte image, met de controles op endpoint, parameters, ruwe payload, feiten en
   herkomst; die dekt pytest niet. Voer de vier imports uit in één `api`-container.
   Behoud één keer lezen via API en dossier met geblokkeerde leverancier en gelijke
   requestteller, en de slotcontrole op de sleutel.

## Budget

Herstelrondes: 2

## Meetbare acceptatie

1. `sh scripts/check.sh` eindigt met exit 0, inclusief `verify-select.sh --check`.
   In de lus draait de server dit volgens het bestaande contract.
2. Toon de selectie met de bestaande `sh scripts/verify-select.sh` op gecontroleerde
   Git-diffs met de onderstaande paden, elk met exit 0. Gebruik hiervoor een tijdelijke
   Git-fixture onder `artifacts/`; laat de branchcode ongemoeid en bewaar de uitvoer.
   Vergelijk de volledige uitvoer met onderstaande tabel, in exact deze volgorde.
   Iedere `<br>` staat voor één regeleinde; extra of ontbrekende regels falen.

   | Gewijzigde paden (ieder genoemd bestand afzonderlijk, tenzij samen vermeld) | Volledige verwachte uitvoer |
   |---|---|
   | `backend/src/aimm/application/http.py` | `sh scripts/check.sh`<br>`docker compose run --build --rm test`<br>`sh scripts/verify-browser.sh` |
   | `frontend/src/lib/api-client.ts` | `sh scripts/check.sh`<br>`sh scripts/verify-browser.sh` |
   | Ieder bestaand bestand onder `frontend/tests/`, afzonderlijk | `sh scripts/check.sh`<br>`sh scripts/verify-browser.sh` |
   | `compose.yaml` | `sh scripts/check.sh`<br>`sh scripts/verify-1b.sh`<br>`sh scripts/verify-deploy.sh` |
   | `backend/src/aimm/application/auth.py` | `sh scripts/check.sh`<br>`docker compose run --build --rm test`<br>`sh scripts/verify-1b.sh` |
   | `frontend/src/lib/api-client.ts` en `backend/src/aimm/application/auth.py` samen | `sh scripts/check.sh`<br>`docker compose run --build --rm test`<br>`sh scripts/verify-1b.sh` |
   | `frontend/tests/smoke.spec.ts` en `backend/src/aimm/application/auth.py` samen | `sh scripts/check.sh`<br>`docker compose run --build --rm test`<br>`sh scripts/verify-1b.sh` |
   | `scripts/verify-browser.sh` en `backend/src/aimm/application/auth.py` samen | `sh scripts/check.sh`<br>`docker compose run --build --rm test`<br>`sh scripts/verify-1b.sh`<br>`sh scripts/verify-browser.sh` |
   | Ieder van de vijf Evidence-paden uit Resultaat 2 | `sh scripts/check.sh`<br>`docker compose run --build --rm test`<br>`sh scripts/verify-f2.6.sh` |
   | Ieder overig bestaand `.py`-bestand onder `backend/src/aimm/evidence/`, plus één nieuw bestand daar | `sh scripts/check.sh`<br>`docker compose run --build --rm test` |
   | `scripts/eodhd-fake.mjs` | `sh scripts/check.sh`<br>`sh scripts/verify-backup.sh`<br>`sh scripts/verify-f2.6.sh` |
   | `scripts/verify-lib.sh` | `sh scripts/check.sh`<br>`sh scripts/verify-1b.sh`<br>`sh scripts/verify-deploy.sh`<br>`sh scripts/verify-release.sh`<br>`sh scripts/verify-backup.sh`<br>`sh scripts/verify-compose-setup.sh`<br>`sh scripts/verify-f2.1.sh`<br>`sh scripts/verify-f2.6.sh`<br>`sh scripts/verify-browser.sh`<br>`sh scripts/verify-cleanup.sh` |

   Geen dubbele commando's of live-scripts; `verify-cleanup` draait zonder `--apply`.
   De bestaande optieafhandeling blijft gelden. Wordt vóór de bouw een ander niet-live
   verify-script toegevoegd, vul alleen daarvoor de verwachte `verify-lib`-uitvoer aan.
3. `sh scripts/verify-browser.sh` eindigt met exit 0 en één geslaagde bestaande
   smoketest én de geslaagde API-faal-/herstelproef uit Resultaat 1. Het log toont
   beide uitkomsten en de bronversie; het eigen wegwerpproject is opgeruimd.
4. `sh scripts/verify-f2.6.sh` en `sh scripts/verify-backup.sh` eindigen met exit 0.
   Het eerste log bevat geen back-upstap, build/start van de back-updienst of wachten
   op back-upjobs. Het tweede toont binnen de bestaande herstelstap zowel de herstelde
   naam als de EODHD-uitkomsten: `DATASET eod current prijzen 4` vóór herstel,
   `restore|succeeded|` en daarna `DATASET eod current prijzen 3`. De `API`-hash en
   de `DATASET`-/`DOSSIER`-regels na herstel zijn gelijk aan de vastgelegde referentie
   vóór de nieuwe revisie. De gelogde `Leveranciersrequests:`-teller is gelijk vóór
   en na het lezen met geblokkeerde leverancier na herstel. Na geslaagde vergelijkingen
   meldt het log `EODHD-herstel: dezelfde data en geen extra leveranciersrequests`.
   Na de sleutelcontrole meldt het `Geen EODHD-sleutel in back-uplogs`.
5. Het log van `sh scripts/verify-f2.6.sh` bevat één `aimm import eodhd`-container met
   vier geslaagde imports, `Leveranciersrequests: 4` na de import, één leesactie met
   geblokkeerde leverancier met gelijke teller, en geen herhaalde of ongeldige import.

## Beoordeelbare acceptatie

- De selectie volgt aantoonbaar de betrokken keten; de proeven gebruiken de bestaande diffmodus.
- Het verslag scheidt twee hefbomen: aantal doorlopen per bouw-/herstelronde en duur
  per proef. Noteer geselecteerde scripts, broncommit, begin/einde en logpaden;
  elk geselecteerd script draait eenmaal per ronde volgens Resultaat 4.
  Vergelijk `verify-browser` met het volledige cached referentielog
  [verify-1b-20261101T213955Z.log](../../../../artifacts/verify-1b-20261101T213955Z.log):
  21:39:55–21:44:09 UTC, inclusief opruimen, 254 seconden. Een later beschikbaar
  volledig geslaagd log op main vervangt dit als referentie. Het log
  `verify-1b-20261111T171805Z.log` is onvolledig en is geen volledige voormeting.
  Gebruik voor beide proeven de eerste tot laatste tijdstempel, inclusief opruimen.
  Benoem verschillen in bronversie, proefinhoud, omgeving en cache; een historisch
  tijdsverschil bewijst geen totale tijdwinst per bouwlus. Vergelijk `verify-f2.6`
  alleen als een volledig vergelijkbaar oud log beschikbaar is; anders blijft die
  besparing onbekend. Start geen aparte voormeting en claim alleen onderbouwde tijdwinst.
- De herstelregel werkt voor beide gevallen: A slaagt, B faalt, herstel raakt alleen B
  (A blijft geldig); herstel raakt `verify-lib.sh` (alle toepasselijke scripts opnieuw).
- De kleine browserproef hergebruikt de bestaande smoketest en browserhelper zonder tweede testsuite.
- Controleer via codelezing dat de EODHD-controle dezelfde back-up en herstelactie
  gebruikt als de bestaande controle op de herstelde naam. Het aantal back-up- en
  herstelaanvragen in `verify-backup` neemt hiervoor niet toe; de bestaande controles blijven behouden.
- Loop via codelezing het browserfaalpad en het API-faal-/herstelpad na: een afwijking
  bereikt `fail`/`must` uit `verify-lib.sh`, eindigt niet-nul en bereikt de EXIT-trap
  voor opruimen. Voeg hiervoor geen aparte zware doorloop of testsuite toe.

## Beschermde invarianten

- `scripts/check.sh`, `scripts/release.sh`, `scripts/deploy.sh`, `.ai/loop.json` en
  `scripts/verify-1b.sh` blijven ongewijzigd.
- Wegwerpprojecten blijven geïsoleerd; `aimm-dev` en echte leveranciers worden niet gebruikt.
- Geen bestaande controle verdwijnt: de volledige fase-1-proef blijft beschikbaar,
  de browserproef blijft bij route-/clientwijzigingen en de herstelcontrole verhuist.
  Een stap die Resultaat 5 uit `verify-f2.6` haalt, blijft gedekt door de daar genoemde test.
- De selector kiest nooit live-scripts. Het bestaande testbeleid blijft leidend.

## Acceptatietest eigenaar

1. Open het bouwverslag van deze lus in PromptManager. Verwacht per bouw-/herstelronde
   één doorloop van elk geselecteerd verify-script volgens Resultaat 4, met broncommit
   en logpad. Verwacht de duur van `verify-browser` naast de volledige historische
   `verify-1b`-referentie, met de beperkingen uit Beoordeelbare acceptatie. Controleer
   daarnaast het verzamelde browser- en herstelbewijs uit Meetbare acceptatie;
   een ontbrekende tijdvergelijking blijft onbekend en geldt niet als bewezen besparing.

## Buiten deze opdracht

Gedeelde wegwerpprojecten, functieanalyse voor selectie, opsplitsing van productcode
en een nieuwe `--paths`-optie. Selectieproeven gebruiken de bestaande Git-invoer.
