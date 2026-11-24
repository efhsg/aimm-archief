# Herstel van een dump met een oudere schemaversie

**Doel:** na verlies van de host herstelt Erwin ook een Drive-dump waarvan de schemaversie
ouder is dan de geïnstalleerde AIMM-release. Dat is nodig als de host uitviel tussen een
migratie en de volgende uurlijkse spiegeling: dan staat zelfs de nieuwste dump op Drive op de
vorige versie.

**Vereiste kwaliteit:** de route gebruikt alleen bestaande mechanismen: een oudere
AIMM-release, herstel via Beheer en daarna de gewone migratie. Er komt geen herstel buiten de
back-updienst.

**Herkomst:** afgesplitst uit [backup-herstelbaar](../backup-herstelbaar/spec.md) (speclus
#184, bevindingen S3 en S9). Nog niet door specreview 293. Erwin bepaalt wanneer dit gebouwd
wordt.

## Resultaat

De back-updienst weigert een dump met een andere Alembic-versie (`docker/backup.sh:140–159`)
en een nieuwe instantie migreert eerst (README, Back-up en herstel). Een dump van vóór de
laatste migratie is op een vervangende host dus niet via Beheer te herstellen.

Bouw:

1. **Route in de README.** Erwin leest de Alembic-versie van de gekozen dump uit, start een
   AIMM-release met die versie op een lege database, herstelt de dump via Beheer en zet daarna
   de huidige release met de gewone migratie in. Het terughalen van de spiegel volgt
   [backup-herstelbaar](../backup-herstelbaar/spec.md), Resultaat 5.
2. **De gekozen dump blijft beschikbaar.** De oudere release gebruikt het bestaande
   Compose-volume `backups` buiten de Drive-spiegel; Erwin kopieert alleen de gekozen dump naar
   dat volume. Anders kan de eerste `daily` van de oudere dienst in een volle spiegel roteren en
   de gekozen dump wissen voordat Beheer hem aanbiedt.

## Meetbare acceptatie

Een wegwerpproject doorloopt de README-route met een synthetische dump op de vorige
Alembic-revisie:

1. Na de eerste `daily` van de oudere release staat de gekozen dump nog in het volume.
2. Het herstel via Beheer slaagt.
3. Na de migratie naar de huidige release staat een bekende waarde uit de dump ongewijzigd in
   de database.

`sh scripts/verify-backup.sh` eindigt daarnaast met exit 0.

## Beoordeelbare acceptatie

Met alleen de README voert Erwin de route uit zonder code te lezen.

## Beschermde invarianten

- De dienst blijft herstel van een andere of onleesbare schemaversie weigeren.
- De Drive-spiegel verandert niet tijdens de route; de timer blijft uit tot na het herstel,
  zoals in backup-herstelbaar.
- `scripts/deploy.sh`, de sync-unit en `setup-agent-docker.sh` blijven ongewijzigd. Geen stap
  draait tegen `aimm-dev` of schrijft in `/srv/aimm-backups`.

## Acceptatietest eigenaar

Draai `sh scripts/verify-backup.sh`: exit 0. Doorloop daarna de README-route in een
wegwerpproject met een dump op de vorige revisie en controleer in Beheer de herstelde data.
