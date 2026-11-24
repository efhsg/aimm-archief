# Herstel van een dump met een oudere schemaversie

**Doel:** na verlies van de host herstelt Erwin een Drive-dump van de direct voorafgaande
uitgerolde schemaversie. Dat is nodig als de host uitviel tussen een migratie en de volgende
uurlijkse spiegeling, wanneer zelfs de nieuwste dump op Drive nog de vorige revisie heeft.
Herstel van andere bewaarde schemaversies blijft een open punt.

**Vereiste kwaliteit:** de route gebruikt alleen bestaande mechanismen: een oudere
AIMM-release, herstel via Beheer en daarna de gewone migratie. Er komt geen herstel buiten de
back-updienst.

**Herkomst:** afgesplitst uit [backup-herstelbaar](../.archive/backup-herstelbaar/spec.md) (speclus
#184, bevindingen S3 en S9). Nog niet door specreview 293. Erwin bepaalt wanneer dit gebouwd
wordt.

## Resultaat

De back-updienst weigert een dump met een andere Alembic-versie (`docker/backup.sh:140–159`)
en een nieuwe instantie migreert eerst (README, Back-up en herstel). Een dump van vóór de
laatste migratie is op een vervangende host dus niet via Beheer te herstellen.

Bouw:

1. **Route in de README.** Voor het veilig stilleggen van de sync en het ophalen en controleren
   van de spiegel volgt Erwin [backup-herstelbaar](../.archive/backup-herstelbaar/spec.md#resultaat),
   Resultaat 5, tot en met de controle van bestandsnamen en bytegelijkheid. Gebruik bij
   `setup-agent-docker.sh` een `BACKUP_DIR` buiten `/srv/aimm-backups` voor de opgehaalde kopie
   en een apart tijdelijk `BACKUP_REMOTE`. De README laat Erwin de Alembic-revisie uit de gekozen
   dump lezen, in de Git-geschiedenis van `main` op `origin` een concrete, startbare commit
   voor de voorafgaande uitgerolde schemaversie aanwijzen en controleren dat de Alembic-head
   van die commit exact gelijk is aan de dumprevisie. Lukt het niet om zo'n commit vast te
   stellen, dan stopt de route. Erwin start die release op een lege database, herstelt de
   dump via Beheer en zet daarna de huidige release met de gewone migratie in.
2. **De gekozen dump blijft beschikbaar.** De oudere release gebruikt het bestaande
   Compose-volume `backups` buiten de Drive-spiegel. Erwin kopieert alleen de gekozen dump uit
   de gecontroleerde kopie naar dat volume. In een volle spiegel kan de eerste `daily` van de
   oudere dienst de gekozen dump wegroteren voordat Beheer hem aanbiedt.

## Meetbare acceptatie

Een wegwerpproject doorloopt de README-route met een synthetische dump die de eerdere
AIMM-release zelf op de direct voorafgaande uitgerolde schemaversie heeft gemaakt:

1. Na de eerste `daily` van de oudere release staat de gekozen dump nog in het volume.
2. Het herstel via Beheer slaagt. Direct na herstel staat de revisie uit de gekozen dump in
   `public.alembic_version`.
3. Na de migratie staat in dezelfde database de Alembic-head van de huidige release en komt
   een herkenbare testwaarde exact overeen met die in de gekozen dump.
4. In hetzelfde Compose-project draaien `api` en `web` met de image-ID's van de images die
   voor dat project uit de commit van de huidige release zijn gebouwd. De API geeft daar
   HTTP 200 op `/health/ready`.

`sh scripts/verify-backup.sh` eindigt daarnaast met exit 0.

## Beoordeelbare acceptatie

Met alleen de README voert Erwin de route uit zonder code te lezen of gegevens van de verloren
host nodig te hebben.

## Beschermde invarianten

- De dienst blijft herstel van een andere of onleesbare schemaversie weigeren.
- De Drive-spiegel blijft tijdens de hele route ongewijzigd. Na het ophalen blijven de
  sync-timer en -service gestopt tot het herstel en de migratie naar de huidige release slagen.
- `scripts/deploy.sh` en `setup-agent-docker.sh` blijven ongewijzigd. Via de bestaande definitie
  in het setupscript krijgt de lokale sync-unit de tijdelijke instellingen uit Resultaat 1.
  Geen stap draait tegen `aimm-dev` of schrijft in `/srv/aimm-backups`.

## Acceptatietest eigenaar

Draai `sh scripts/verify-backup.sh` en verwacht exit 0. Doorloop daarna de README-route in een
wegwerpproject met een wegwerpspiegel. Controleer de meetbare criteria en bekijk de herstelde
data in Beheer. Vergelijk de bestandsnamen en inhoud van de wegwerpspiegel vóór en na de
geslaagde route. Verwacht exacte gelijkheid.

Volg de README ook bij geweigerd of mislukt herstel en beoordeel in de README het geval waarin
de migratie na geslaagd herstel mislukt. Controleer voor beide foutpaden dat de route stopt, de
sync-timer en -service gestopt blijven en voor de wegwerpspiegel dezelfde gelijkheid geldt.
Controleer in de README dat de route vóór de start van een AIMM-release stopt als Erwin geen
commit kan vaststellen die aan de eisen van Resultaat 1 voldoet.
