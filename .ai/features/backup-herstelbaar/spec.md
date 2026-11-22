# Back-up vóór de eerste blijvende analyse

**Doel:** vóór de Ahold-analyse ziet Erwin per back-up of hij die via Beheer kan herstellen.
Een back-up blijft 30 dagen bestaan, en het is vastgelegd waar de kopie buiten de host staat
en hoe je daaruit herstelt.

**Vereiste kwaliteit:** wat het menu als herstelbaar toont, herstelt de back-updienst ook.
Wat hij weigert, toont het menu niet als herstelbaar, ook direct na een migratie. Er wordt
geen back-up verwijderd die de nieuwe bewaarregel zou houden.

## Resultaat

De [evaluatie van fase 2, F3](../../../project/evaluaties/fase-2/functionaliteit.md#f3--herstel-van-een-back-up-werkt-alleen-binnen-één-schemaversie)
vond twee gaten. Stand op 23 november, gelezen op de host:

- **Herstelbaarheid onzichtbaar.** Herstel via Beheer weigert een back-up met een andere
  Alembic-versie dan de database. Dat blijkt pas bij de poging.
- **Bewaartermijn is een week, geen 30 dagen.** De rotatie houdt 30 bestanden van alle soorten
  samen. Elke deploy maakt een `manual`-back-up. Daardoor beslaan de 30 bestanden in
  `/srv/aimm-backups` alleen 16 tot en met 22 november: 23 `manual` en 6 `daily`.
- **Kopie buiten de host bestaat al, maar staat niet in AIMM.** De user-timer
  `pma-aimm-backup-sync` draait elk uur `rclone sync /srv/aimm-backups
  gdrive:bu/lenovo-ubuntu/aimm`. PromptManager richt die in, met `setup-agent-docker.sh`. Op
  Drive staan dezelfde 30 dumps. README en techstack noemen dit niet.

Bouw:

1. **Schemaversie per bestand.** De back-updienst legt bij elk eigen bestand de schemaversie
   vast in de lijst voor het menu. Gebruik daarvoor de bestaande `dump_version` in
   `docker/backup.sh`; een onleesbare versie blijft leeg. De API geeft per bestand de
   schemaversie en of het bestand herstelbaar is. Herstelbaar betekent: dezelfde versie als de
   database op het moment van lezen. Beheer toont die twee gegevens. Een niet-herstelbaar
   bestand heeft geen knop **Herstellen**, maar een reden met beide versies.
2. **Bewaarregel per soort.** De rotatie houdt maximaal 30 eigen bestanden per soort (`daily`,
   `manual`, `pre-restore`). De oudste gaan eerst. De dagelijkse reeks beslaat zo 30 dagen;
   deploys verdringen die niet meer.
3. **Vastleggen.** [Techstack → Back-up](../../../project/aimm_techstack.md#back-up--vastgesteld)
   en [README → Back-up en herstel](../../../README.md#back-up-en-herstel) noemen de bewaarregel
   en de kopie buiten de host: bestemming, frequentie, spiegeling inclusief rotatie, en
   eigenaar van de inrichting (PromptManager). De README beschrijft in commando's hoe een dump
   van Drive terug in de back-upmap komt, zodat Beheer hem toont. Let op: de map is van
   `pma-docker`. Werk bij F3 in de evaluatie de afhandeling bij.

## Meetbare acceptatie

`sh scripts/verify-backup.sh` eindigt met exit 0 en toetst daarnaast:

1. Na een back-up toont de overzichtsroute die back-up met de schemaversie van de database en
   als herstelbaar. Een back-up met een andere schemaversie toont beide versies en is niet
   herstelbaar. Een bestand zonder leesbare versie is niet herstelbaar.
2. Wijzigt de schemaversie van de database zonder nieuwe back-up, dan wordt een eerder
   herstelbare back-up in het volgende overzicht niet-herstelbaar.
3. Met 31 `daily`, 31 `manual` en 2 `pre-restore` eigen bestanden en één vreemd bestand blijven
   na rotatie 30 `daily`, 30 `manual`, 2 `pre-restore` en het vreemde bestand over. Van `daily`
   en `manual` gaat het oudste bestand weg.
4. De bestaande stappen van `verify-backup.sh` slagen ongewijzigd. Alleen de stap met 31 eigen
   bestanden past zich aan de bewaarregel per soort aan.

## Beoordeelbare acceptatie

Beheer laat zonder uitleg zien welke back-ups herstelbaar zijn en waarom de andere dat niet
zijn. Met alleen de README kan Erwin een dump van Drive terugzetten en via Beheer herstellen.
De techstack en de README spreken elkaar en de timer niet tegen.

## Beschermde invarianten

- De back-updienst blijft herstel van een andere schemaversie weigeren, ook als de lijst iets
  anders zegt. Herstel maakt eerst een `pre-restore`-back-up.
- Bestaande back-ups blijven herstelbaar zoals nu. De overgang naar de nieuwe bewaarregel
  verwijdert geen bestand dat de oude regel nog hield.
- De rotatie raakt alleen eigen bestanden en `documents/` niet. Schema `backup` blijft buiten
  de dump. `AIMM_BACKUP_DIR` blijft alleen voor `aimm-dev`.
- De sync-unit en `setup-agent-docker.sh` horen bij PromptManager en blijven ongewijzigd. Geen
  enkele stap test tegen `aimm-dev` of schrijft in `/srv/aimm-backups`.

## Acceptatietest eigenaar

Draai `sh scripts/verify-backup.sh` op de featurebranch (exit 0, log
`artifacts/verify-backup-<UTC>.log`). Open in de acceptatieomgeving **Beheer**, maak een
back-up en controleer dat die herstelbaar is, met de schemaversie erbij.
