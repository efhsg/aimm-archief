# F2.9 — Herhaalbare live-proef voor kalender en bevestiging

**Status:** opgesteld op 9 november 2026 na de evaluatie van loop 110; op 9 november door
Erwin akkoord bevonden en daarna vereenvoudigd (naamregel voor live-proeven, geen aparte
uitzonderingssectie, verify-scripts niet meer beschermd).
**Plan:** [plan van aanpak §5, F2.9](../../../project/aimm_plan_van_aanpak.md#5-fase-2--aandelendossier-en-eerste-data-import).
**Aanleiding:** loop 110 ([verslag](../.archive/f2-9-bevestiging/implementation/report.md)).
De eigenaartest van [F2.9 bevestiging](../.archive/f2-9-bevestiging/spec.md) lag op aimm-dev na
de release, en kon daardoor niet in de lus draaien. Een eenmalig proefscript in `artifacts/`
bewees het gedrag met echte gegevens, maar verdween met de worktree. De review van loop 110
vond ook R1-F1: de netwerkproef in `backend/tests/test_kalender_integration.py` blokkeert
alleen nepbronnen die de CLI niet gebruikt.
**Bronnen:** [workflow → Acceptatietest eigenaar](../../../.claude/rules/workflow.md#ontwikkelcyclus);
[testing](../../../.claude/rules/testing.md); `scripts/verify-esef-live.sh` en
`scripts/verify-f2.6-live.sh` als voorbeeld.
**Cyclus:** [lus van PromptManager](../../../.claude/rules/workflow.md#lus-van-promptmanager);
de voortgang staat alleen in de todo.

## Resultaat

### 1. `scripts/verify-f2.9-live.sh`

Een live-proef op `verify-lib.sh`, alleen op aanvraag, in een eigen wegwerpproject met de
branchcode; nooit aimm-dev.

- Weigert met exit 2 en zonder iets te starten als `EODHD_API_KEY` in de omgeving ontbreekt.
  De sleutel gaat alleen via `-e EODHD_API_KEY` naar de importcontainer, nooit op een
  opdrachtregel of in het log, net als in `verify-f2.6-live.sh`.
- Maakt Ahold Delhaize aan met de `esef`-identifier `724500C9GNBV20UYRX36` en de
  `eodhd`-identifier `AD.AS` op één notering.
- Importeert ESEF-filing 23719 (`aimm import esef <effect-id> --filing 23719`, gratis) en de
  EODHD-`fundamentals` (één data-request).
- Draait de drie stappen van de eigenaartest van F2.9 bevestiging: `kalender toon`, de
  boekjaren 2025 (2024-12-30 t/m 2025-12-28, sleutel 2025-12-31) en 2024 (2024-01-01 t/m
  2024-12-29, sleutel 2024-12-31) vastleggen met bron "ESEF filing 23719", opnieuw
  `kalender toon`, en `bevestiging`.
- Controleert de uitvoer met letterlijke regels uit de CLI. Stromen staan als
  `<begrip> boekjaar <label>: <status>`, standen als `<begrip> op <einddatum>: <status>`:
  - voorstel `boekjaar 2024-01-01 t/m 2024-12-29 (364 dagen), filing 23719` en
    `boekjaar 2024-12-30 t/m 2025-12-28 (364 dagen), filing 23719`;
  - `netto_omzet boekjaar 2025: bevestigd` en `liquide_middelen op 2025-12-28: bevestigd`;
  - `netto_omzet boekjaar 2024: conflict — esef 89356000000.0, eodhd 89357000000.00`;
  - `liquide_middelen op 2024-12-29: conflict — esef 6157000000.0, eodhd 6169000000.00`;
  - `kortlopende_beleggingen op 2024-12-29: conflict — esef 323000000.0, eodhd 40000000.00`;
  - `handelsvorderingen op 2024-12-29: conflict — esef 2721000000.0, eodhd 2946000000.00`;
  - `resultaat_voor_belasting boekjaar 2025: één bron`, met `esef 2895000000.0 EUR — filing 23719`.
- Zoekt na afloop de sleutel in het log en in de containerlogs van `api` en `db`; een treffer
  is een afwijking.
- Eindigt met `VERIFICATIE GESLAAGD` en ruimt het wegwerpproject op, ook bij een afwijking.
- Heeft EODHD zijn waarden gewijzigd, dan faalt de proef met de afwijkende regel in het log.
  Erwin beoordeelt dan of de verwachting moet worden bijgewerkt.

Op 9 november gaf een eenmalige proef met deze stappen en controles exit 0 op `ba6ac59`
(zie het verslag van loop 110).

### 2. Netwerkproef van het leespad (R1-F1)

De test in `backend/tests/test_kalender_integration.py` die nu `register.error` zet en
`eodhd.urls` telt, blokkeert en telt voortaan het transport dat de CLI werkelijk kan
gebruiken. Voorbeeld: `read_code` in `verify-esef-live.sh`, dat `socket.create_connection`
en `urllib.request.urlopen` vervangt. Tijdens `kalender toon` en `bevestiging` is het aantal
netwerkaanroepen 0. De bestaande inhoudelijke asserties blijven.

### 3. Naamregel voor live-proeven

- `scripts/verify-select.sh` herkent een live-proef aan de naam `verify-*-live.sh`: zo'n
  script wordt nooit geselecteerd en hoeft niet in de lijst. De vaste lijst houdt alleen
  `verify-lib`, `verify-cleanup` en `verify-select`. `verify-f2.6-live.sh` en
  `verify-esef-live.sh` vallen daarna onder de naamregel.
- [testing.md](../../../.claude/rules/testing.md): één regel voor de naamregel ("een
  `verify-*-live.sh` spreekt een echte bron aan en draait alleen als de opdracht erom
  vraagt") in plaats van de losse regels per live-script; de lijst met uitzonderingen
  volgt de nieuwe vaste lijst.
- README: één regel voor `verify-f2.9-live.sh` in de tabel met scripts.

### 4. Verify-scripts niet meer beschermd

`.ai/loop.json` verliest `scripts/verify-*` uit `protected_paths`; de rest van de lijst blijft.
De lus oordeelt met `check_commands` (`check.sh` en de integratiesuite), niet met de
verify-scripts; de review ziet hun diff. In runs 93–110 gaf dit pad 5 van de 16 stops.

`.ai/loop.json`, `scripts/verify-f2.9-live.sh` en `scripts/verify-select.sh` zijn bij de start
van deze run nog beschermd; de lus legt die wijzigingen samen met de diff aan Erwin voor.

## Meetbare acceptatie

1. Zonder `EODHD_API_KEY` geeft `sh scripts/verify-f2.9-live.sh` exit 2. Er is geen project,
   container of logbestand van een wegwerpproject aangemaakt.
2. `sh scripts/check.sh` is groen, inclusief `verify-select.sh --check`. Een wijziging aan
   een `verify-*-live.sh` selecteert geen verify-script; een wijziging aan `verify-lib.sh`
   selecteert nog steeds alle niet-live verify-scripts.
3. De aangepaste test faalt als het leespad een netwerkaanroep doet. Toon dat éénmalig met
   een tijdelijke aanroep van `urllib.request.urlopen` in `use_cases.confirmation`, en zet
   de uitkomst in het verslag; daarna verwijderen.
4. De integratiesuite is groen.

## Beoordeelbare acceptatie

- `verify-f2.9-live.sh` volgt `verify-f2.6-live.sh` en `verify-esef-live.sh`: het gebruikt
  het wegwerpproject van `verify-lib.sh` en bevat geen eigen opstart- of opruimlogica.
- De controles in het script zijn de letterlijke regels uit §1, geen losse of afgeleide
  patronen. Bij een afwijking staat de afwijkende regel in het log.
- De netwerkblokkade in de test volgt `read_code` uit `verify-esef-live.sh`, zonder nieuwe
  mockinfrastructuur.
- De naamregel staat één keer in `verify-select.sh` en één keer in `testing.md`; de README en
  `testing.md` herhalen geen regels per live-proef.

## Beschermde invarianten

- Geen wijziging aan productcode of gedrag van F2.9; alleen de twee scripts, `.ai/loop.json`
  (één regel), de test en de documentatie. Andere beschermde paden blijven ongewijzigd.
- Geen sleutel in Git, logs, `artifacts/` of de opdrachtregel.

## Acceptatietest eigenaar

1. Draai in de werkboom van de deliverybranch, met `EODHD_API_KEY` in de omgeving:

   ```bash
   sh scripts/verify-f2.9-live.sh
   ```

   Verwacht: exit 0 en `VERIFICATIE GESLAAGD`. Het log bevat de bronversie (begin en
   einde gelijk, werkboom schoon), de twee imports, alle regels uit §1 en "Sleutel niet
   gevonden".

Deze stap mag één betaalde EODHD-request doen (`fundamentals` voor `AD.AS`); andere betaalde
aanroepen niet.

Akkoord als de stap exit 0 geeft. Ontbreekt de sleutel in de omgeving van de
acceptatieproef, dan blijft de stap open en draait Erwin dit ene commando zelf in de
werkboom van de branch.

## Buiten deze opdracht

- De volgende specs van F2.9: handmatige waarneming, en keuze en snapshot. Die breiden dit
  script uit waar hun eigenaartest echte gegevens vraagt.
- De lengte van de uitvoer van `bevestiging`: 2175 niet-gekoppelde EODHD-waarden voor Ahold.
- De plaats van de knop Accept in PromptManager.
