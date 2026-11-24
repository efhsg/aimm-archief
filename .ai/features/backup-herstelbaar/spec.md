# Back-up vóór de eerste blijvende analyse

**Doel:** vóór de Ahold-analyse ziet Erwin per back-up of de schemaversie bij de database past.
Daardoor weet hij welke back-ups Beheer kan terugzetten. AIMM bewaart tot 30 geslaagde
dagback-ups. Er is vastgelegd waar de kopie buiten de host staat en hoe je daaruit terugzet.

**Vereiste kwaliteit:** het menu toont **schemaversie past** precies wanneer de back-updienst
het herstel niet op de versie weigert, ook direct na een migratie. Of een herstel slaagt, blijft
de uitkomst van de aanvraag. Vanaf de eerste rotatie door de nieuwe dienst verdwijnt geen
bestand dat de bewaarregel per soort houdt.

## Resultaat

Aanleiding is [F3 in de evaluatie van fase 2](../../../project/evaluaties/fase-2/functionaliteit.md#f3--herstel-van-een-back-up-werkt-alleen-binnen-één-schemaversie).

1. **Schemaversie per bestand.** De back-updienst legt bij elk eigen bestand de schemaversie
   vast. Gebruik daarvoor de bestaande `dump_version` uit `docker/backup.sh`. Bestaande
   bestanden krijgen hun versie bij de start van de dienst. Het overzicht geeft per bestand
   de schemaversie en of die past bij de database op het moment van lezen. Bij een passende
   back-up toont Beheer **schemaversie past** met **Herstellen**. Bij afwijking toont Beheer
   beide versies, bij een onleesbare versie welke versie onbekend is, telkens zonder herstelknop.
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
   van het beleid. Schrap bij **Tekst uit bronbestanden** de uitzondering voor oorspronkelijke
   bestanden en behoud de verwijzing naar **Back-up**. Beheer krijgt de regel in de bestaande
   menutekst. F2.5 in het [plan van aanpak](../../../project/aimm_plan_van_aanpak.md) en de
   rotatiezin in de [README](../../../README.md#back-up-en-herstel) verwijzen naar die bron.
   Werk de afhandeling van F3 in de evaluatie bij.
5. **Kopie buiten de host.** De README legt vast wie de uurlijkse `rclone sync` van
   `/srv/aimm-backups` naar `gdrive:bu/lenovo-ubuntu/aimm` inricht en hoe rotatie doorwerkt.
   Ze geeft commando's voor een vervangende host. Stop een bestaande `pma-aimm-backup-sync.timer`
   en bijbehorende service vóór de inrichting. Start PromptManagers `setup-agent-docker.sh`
   met `BACKUP_REMOTE` ingesteld op een apart tijdelijk doel. Stop timer en service opnieuw.
   Kopieer de volledige Drive-spiegel inclusief `documents/` naar de back-upmap
   van `pma-docker` en controleer bestandsnamen en bytegelijkheid vóór `backup` start. Start met
   een passende databaseschemaversie en herstel via Beheer een dump uit de spiegel. De README
   beschrijft hoe de gekozen dump beschikbaar blijft tot geslaagd herstel, ook na rotatie door
   de eerste `daily`. Maak via **Back-up maken** een nieuwe dump zodra Beheer geslaagd herstel
   meldt. Richt de sync naar de echte spiegel pas in na de succesmelding van die back-up.
   Bij documentverlies verwijst de README naar het bestaande herstelpad. Herstel over
   schemaversies valt buiten deze opdracht.

## Meetbare acceptatie

`sh scripts/verify-backup.sh` eindigt met exit 0 en toetst daarnaast de status via de bestaande
API en de rotatie via de bestaande bestandscontrole in `/backups`.

1. Controleer via de API schemaversie, passendheid en reden voor alle versiegevallen uit
   Resultaat 1. Bij een ontbrekende actuele Alembic-versie blijft de leesbare lijst beschikbaar.
   Vraag via de bestaande API herstel aan met een onleesbare dumpversie bij een leesbare
   databaseversie en met een voorheen passende dump nadat de databaseversie is weggenomen.
   De dienst weigert beide aanvragen met status `failed` en de bijbehorende versiereden. Data
   en versie-informatie blijven ongewijzigd en er komt geen `pre-restore` bij.
2. Wijzig de schemaversie van de database terwijl de dienst stilstaat. Een eerder passende
   back-up past in het volgende overzicht niet meer.
3. Start de dienst met een bestaande passende dump die nog niet in het overzicht staat. Het
   eerste bijgewerkte overzicht toont haar versie en er komen nul `manual`-dumps bij. Start met
   alleen afwijkende dumps bij een gemigreerde database. Er verschijnt één nieuwe passende
   `manual`. Wijzig de versie opnieuw terwijl de dienst draait, de `daily` van die dag al is
   geslaagd en een aanvraag loopt die geen passende dump oplevert. De eerste ronde waarin de
   aanvraag klaar is en de nieuwe versie leesbaar is, start precies één poging voor een passende
   `manual`. De dump verschijnt zonder herstart. Bij schone start ligt er na de eerste back-up
   precies één dump, een `daily`.
4. Met 31 `daily`, 31 `manual` en 2 `pre-restore` eigen bestanden en één vreemd bestand blijven
   na rotatie 30 `daily`, 30 `manual`, 2 `pre-restore` en het vreemde bestand over. Van `daily`
   en `manual` gaat het oudste bestand weg. Herstel de oudste van 30 passende `pre-restore`-dumps.
   Het herstel slaagt en de 30 nieuwste `pre-restore`-dumps blijven staan. Vul voor de bestaande
   foutproef in de hersteltransactie de reeks aan tot 30 `pre-restore`-dumps. Na de mislukte
   poging is de database ongewijzigd en blijven exact de 30 nieuwste staan, inclusief de nieuwe
   dump. De tellingen vóór en na herstel volgen de regel per soort. De overige controles behouden
   hun verwachte uitkomst.

## Beoordeelbare acceptatie

De weergave uit Resultaat 1 is zonder uitleg te begrijpen ([UI-regels](../../../.claude/rules/ui.md)).
Met alleen de README kan Erwin Resultaat 5 veilig op een vervangende host uitvoeren. De
techstack, F2.5, de README, de menutekst en de timer zijn consistent.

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

Draai `sh scripts/verify-backup.sh` op de featurebranch. Verwacht exit 0 en log
`artifacts/verify-backup-<UTC>.log`. Doorloop vóór release Resultaat 5 op een geïsoleerde
vervangende proefhost met eigen systemd-units en een `BACKUP_DIR` buiten `/srv/aimm-backups`.
Gebruik een wegwerpspiegel als einddoel en een apart tijdelijk wegwerpdoel. Controleer direct
na de setup dat de timer actief is en `ExecStart` van de geladen sync-service de proefmap en
het tijdelijke doel gebruikt.

Koppel `BACKUP_DIR` via een tijdelijke Compose-override aan `/backups` van `backup` in één
wegwerp-Compose-project. Laat `AIMM_BACKUP_DIR` leeg. Begin met een spiegel met een bekend
document en 30 eerdere `daily`-dumps. Kies de oudste, passend bij de database en met een
herkenbare waarde. Controleer de kopie volgens Resultaat 5 en start `backup` expliciet.
Na de eerste geslaagde `daily` toont Beheer voor de gekozen dump nog **schemaversie past**.
Laat de eerste hersteltransactie via Beheer voor die dump mislukken met de blokkade uit
`scripts/verify-backup.sh`. Controleer tijdens de aanvraag en na de mislukking dat de
sync-timer en -service uit staan. De wegwerpspiegel houdt tot geslaagd herstel dezelfde
bestandsnamen en bytes als vóór de setup. Hef de blokkade op, herstel dezelfde dump en
controleer de exacte waarde uit die dump in de database. Maak de nieuwe back-up volgens
Resultaat 5. Controleer na de eerste sync dat de nieuwe `manual` op de wegwerpspiegel
bytegelijk is aan die in de proefmap en exact de herstelde waarde bevat. Het bekende
document blijft ongewijzigd.

Controleer in hetzelfde project de Beheer-uitkomsten van Resultaat 1 bij een afwijkende
versie, een onleesbare dumpversie en, voor alle bestanden, een onleesbare databaseversie.
