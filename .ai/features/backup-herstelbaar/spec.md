# Back-up vóór de eerste blijvende analyse

**Doel:** vóór de Ahold-analyse ziet Erwin per back-up of de schemaversie bij de database past.
Daardoor weet hij welke back-ups Beheer kan terugzetten. De dagelijkse reeks blijft 30 back-ups
lang. Er is vastgelegd waar de kopie buiten de host staat en hoe je daaruit terugzet.

**Vereiste kwaliteit:** het menu toont **schemaversie past** precies wanneer de back-updienst
het herstel niet op de versie weigert, ook direct na een migratie. Of een herstel slaagt, blijft
de uitkomst van de aanvraag. Vanaf de eerste rotatie door de nieuwe dienst verdwijnt geen
bestand dat de bewaarregel per soort houdt.

## Resultaat

De [evaluatie van fase 2, F3](../../../project/evaluaties/fase-2/functionaliteit.md#f3--herstel-van-een-back-up-werkt-alleen-binnen-één-schemaversie)
vond twee gaten. Op 23 november op de host waargenomen:

- Herstel via Beheer weigert een back-up met een andere Alembic-versie. Dat blijkt pas bij de
  poging.
- De rotatie houdt 30 bestanden van alle soorten samen. Elke deploy maakt een
  `manual`-back-up, dus deploys verdringen de dagelijkse reeks. De 30 bestanden besloegen
  maar zeven dagen.
- De kopie buiten de host bestaat al, maar AIMM beschrijft haar niet. De user-timer
  `pma-aimm-backup-sync` (inrichting: `setup-agent-docker.sh` van PromptManager) draait elk uur
  `rclone sync /srv/aimm-backups gdrive:bu/lenovo-ubuntu/aimm`. De nieuwste dump op Drive was
  bytegelijk aan de lokale; de documenten telden 13 tegen 13.

Bouw:

1. **Schemaversie per bestand.** De back-updienst legt bij elk eigen bestand de schemaversie
   vast. Gebruik daarvoor de bestaande `dump_version` uit `docker/backup.sh`. Bestaande
   bestanden krijgen hun versie bij de start van de dienst. Het overzicht geeft per bestand
   de schemaversie en of die past bij de database op het moment van lezen. Beheer toont
   **schemaversie past** met de knop **Herstellen**. In alle andere gevallen staat er een
   reden en geen knop: bij een andere versie met beide versies, en bij een onleesbare dump- of
   databaseversie als onbekend.
2. **Passend herstelpunt na een migratie.** Heeft na de start van de dienst geen enkel eigen
   bestand de schemaversie van de database, dan maakt de dienst meteen een
   `manual`-back-up. Zo is er na elke release met een migratie direct een herstelpunt, ook na
   de migratie die deze opdracht zelf meebrengt.
3. **Bewaarregel per soort.** Na elke back-up blijven per soort (`daily`, `manual`,
   `pre-restore`) de 30 nieuwste eigen bestanden staan. De dagelijkse reeks dekt zo 30 UTC-dagen
   waarop de dienst draaide; een dag zonder draaiende dienst geeft geen dagelijkse back-up. De
   deployback-up van deze release maakt de oude dienst nog. Die roteert dus nog eenmaal volgens
   de oude regel.
4. **Vastleggen.** De bewaarregel staat in
   [Techstack → Back-up](../../../project/aimm_techstack.md#back-up--vastgesteld), de eigenaar
   van het beleid. Beheer krijgt dezelfde regel in de bestaande menutekst. De
   [README → Back-up en herstel](../../../README.md#back-up-en-herstel) beschrijft de kopie buiten
   de host: bestemming, uurlijkse spiegeling inclusief rotatie, en eigenaar van de inrichting.
   Ze geeft ook in commando's hoe een dump van Drive terug in de back-upmap van `pma-docker`
   komt. Op een lege vervangende host gebeurt dat vóórdat de timer spiegelt. Bij
   documentverlies verwijst de README naar het bestaande herstelpad. Werk bij F3 in de
   evaluatie de afhandeling bij.

## Meetbare acceptatie

`sh scripts/verify-backup.sh` eindigt met exit 0 en toetst daarnaast via de bestaande API:

1. Een back-up met de schemaversie van de database toont die versie met **past**. Een back-up
   met een andere versie toont beide versies en past niet. Een bestand zonder leesbare versie
   past niet.
2. Wijzigt de schemaversie van de database zonder nieuwe back-up, dan past een eerder passende
   back-up in het volgende overzicht niet meer.
3. Start de dienst terwijl geen eigen bestand de schemaversie van de database heeft, dan staat
   er daarna één nieuwe `manual`-back-up die past.
4. Met 31 `daily`, 31 `manual` en 2 `pre-restore` eigen bestanden en één vreemd bestand blijven
   na rotatie 30 `daily`, 30 `manual`, 2 `pre-restore` en het vreemde bestand over. Van `daily`
   en `manual` gaat het oudste bestand weg. De tellingen vóór en na herstel volgen deze regel
   per soort. De overige bestaande stappen slagen ongewijzigd.

## Beoordeelbare acceptatie

Beheer laat zonder uitleg zien welke back-ups passen en waarom de andere niet passen
([UI-regels](../../../.claude/rules/ui.md)). Met alleen de README kan Erwin een dump van Drive
terugzetten en via Beheer herstellen. De techstack, de README, de menutekst en de timer spreken
elkaar niet tegen.

## Beschermde invarianten

- De dienst blijft herstel van een andere of onleesbare schemaversie weigeren, wat de lijst ook
  zegt. Herstel maakt eerst een `pre-restore`-back-up en loopt in één transactie.
- Het overzicht en de aanvragen lopen via de bestaande Backups-module en de bestaande route
  achter de single-user toegang. Er komt geen nieuwe route en geen herstel buiten de dienst.
- De rotatie raakt alleen eigen bestanden en niet `documents/`. Schema `backup` blijft buiten de
  dump. `AIMM_BACKUP_DIR` blijft alleen voor `aimm-dev`.
- `scripts/deploy.sh`, de sync-unit en `setup-agent-docker.sh` blijven ongewijzigd. Geen stap
  test tegen `aimm-dev` of schrijft in `/srv/aimm-backups`.

## Acceptatietest eigenaar

Draai `sh scripts/verify-backup.sh` op de featurebranch: exit 0, log
`artifacts/verify-backup-<UTC>.log`. De acceptatieomgeving start de back-updienst niet. Beheer
bekijkt Erwin daarom na de release op `aimm-dev`; daar hoort minstens één bestand met
**schemaversie past** te staan.
