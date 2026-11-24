# Back-up vóór de eerste blijvende analyse

**Doel:** vóór de Ahold-analyse ziet Erwin per back-up of de schemaversie bij de database past.
Daardoor weet hij welke back-ups Beheer kan terugzetten. AIMM bewaart tot 30 geslaagde
dagback-ups. Er is vastgelegd waar de kopie buiten de host staat en hoe je daaruit terugzet.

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
2. **Passend herstelpunt na een migratie.** Bij start en bij een leesbare wijziging van de
   schemaversie maakt de dienst een `manual` als geen eigen dump past. Dit geldt ook voor de
   migratie van deze release. De poging begint in de eerste controleronde waarin de nieuwe
   versie leesbaar is en een eventuele lopende aanvraag klaar is. Na slagen verschijnt de dump
   in het overzicht. Bij de eerste start van een schone instantie met lege back-upmap maakt de
   dienst alleen de gebruikelijke `daily`.
3. **Bewaarregel per soort.** Na elke back-up blijven per soort (`daily`, `manual`,
   `pre-restore`) de 30 nieuwste eigen bestanden staan. Bij `pre-restore` gebeurt de rotatie
   pas na afloop van de herstelpoging. De dagelijkse reeks groeit met geslaagde dagback-ups
   vanaf de reeks die na de laatste rotatie door de oude dienst overblijft bij deze deploy.
4. **Vastleggen.** De bewaarregel staat in
   [Techstack → Back-up](../../../project/aimm_techstack.md#back-up--vastgesteld), de eigenaar
   van het beleid. Beheer krijgt dezelfde regel in de bestaande menutekst. F2.5 in het
   [plan van aanpak](../../../project/aimm_plan_van_aanpak.md) en de bestaande rotatiezin in de
   [README](../../../README.md#back-up-en-herstel) verwijzen naar die bron. De README beschrijft
   de bestemming buiten de host, de uurlijkse spiegeling inclusief rotatie en wie die inricht.
   Ze geeft commando's om op een vervangende host de timer en een lopende sync zo nodig te
   stoppen, de volledige Drive-spiegel inclusief `documents/` in de back-upmap van `pma-docker`
   terug te zetten en de inhoud tegen Drive te controleren. Schakel de timer pas na die controle
   in. Wacht ook met inrichting die de timer inschakelt. De README beschrijft hoe Erwin de
   Alembic-versie van de dump uitleest, een AIMM-release met die versie kiest en een lege
   database op die versie gereedmaakt vóór herstel in Beheer. Voor dit herstel gebruikt de
   oudere dienst het bestaande Compose-volume `backups` buiten de spiegel. Erwin kopieert
   vooraf alleen de gekozen dump naar dat volume. Bij documentverlies verwijst de README
   naar het bestaande herstelpad. Werk de afhandeling van F3 in de evaluatie bij.

## Meetbare acceptatie

`sh scripts/verify-backup.sh` eindigt met exit 0 en toetst daarnaast via de bestaande API:

1. Een back-up met de schemaversie van de database toont die versie met **past**. Een back-up
   met een andere versie toont beide versies en past niet. Een bestand zonder leesbare versie
   past niet. Ontbreekt de actuele Alembic-versie terwijl de back-uplijst leesbaar is, dan
   blijft het overzicht beschikbaar met **onbekende databaseversie** als reden.
2. Wijzig de schemaversie van de database terwijl de dienst stilstaat. Een eerder passende
   back-up past in het volgende overzicht niet meer.
3. Start de dienst bij een gemigreerde database met alleen dumps van een andere versie. Er
   verschijnt één nieuwe passende `manual`. Wijzig de versie opnieuw terwijl dezelfde dienst
   draait en de `daily` van die dag al is geslaagd. Ook dan verschijnt één nieuwe passende
   `manual` volgens het moment in Resultaat 2, zonder herstart. Bij schone start ligt er na de
   eerste back-up precies één dump, een `daily`.
4. Met 31 `daily`, 31 `manual` en 2 `pre-restore` eigen bestanden en één vreemd bestand blijven
   na rotatie 30 `daily`, 30 `manual`, 2 `pre-restore` en het vreemde bestand over. Van `daily`
   en `manual` gaat het oudste bestand weg. Herstel de oudste van 30 passende `pre-restore`-dumps.
   Het herstel slaagt, waarna de 30 nieuwste `pre-restore`-dumps overblijven. De tellingen vóór
   en na herstel volgen de regel per soort. De overige controles behouden hun verwachte uitkomst.

## Beoordeelbare acceptatie

Beheer laat zonder uitleg zien welke back-ups passen en waarom de andere niet passen
([UI-regels](../../../.claude/rules/ui.md)). Bij een onbekende databaseversie ontbreekt de
herstelknop bij elk bestand. Met alleen de README kan Erwin op een vervangende host de spiegel
veilig terughalen en een dump van Drive via Beheer herstellen. Dat lukt ook met een dump van
vóór de laatste migratie die bij de eerste rotatie van de oudere dienst uit de volle spiegel
zou verdwijnen. De techstack, F2.5, de README, de menutekst en de timer zijn consistent.

## Beschermde invarianten

- De dienst blijft herstel van een andere of onleesbare schemaversie weigeren, wat de lijst ook
  zegt. Herstel maakt eerst een `pre-restore`-back-up en loopt in één transactie.
- Het overzicht en de aanvragen lopen via de bestaande Backups-module en de bestaande route
  achter de single-user toegang. Er komt geen nieuwe route en geen herstel buiten de dienst.
- De rotatie raakt alleen eigen bestanden en niet `documents/`. Schema `backup` blijft buiten de
  dump. `AIMM_BACKUP_DIR` blijft alleen voor `aimm-dev`.
- `scripts/deploy.sh`, de sync-unit en `setup-agent-docker.sh` blijven ongewijzigd. Geen
  teststap draait tegen `aimm-dev` of schrijft in `/srv/aimm-backups`.

## Acceptatietest eigenaar

Draai `sh scripts/verify-backup.sh` op de featurebranch: exit 0, log
`artifacts/verify-backup-<UTC>.log`. De acceptatieomgeving start de back-updienst niet. Beheer
bekijkt Erwin daarom na de release op `aimm-dev`; daar hoort minstens één bestand met
**schemaversie past** te staan.
