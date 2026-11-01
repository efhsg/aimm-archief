# AIMM — Implementatieverslag fase 2

Voorgaande uitvoering en auditherstel: [archief fase 1](aimm_implementation_report_phase1.md).

## Databaseback-up (Claude, 1 november)

Branch `feature/db-backup`: `2cb73b8` deelt de wegwerpprojectlogica van `verify-1b.sh`
in `scripts/verify-lib.sh`; `0d2a4d7` voegt de back-up toe volgens het
[back-upbeleid](aimm_techstack.md#back-up--vastgesteld). Niet gemerged; aimm-dev is
niet gebruikt of gewijzigd.

**Keuze.** Een aparte Compose-dienst `backup` maakt en herstelt de dumps met de
migratierol, net als `migrate`, en de API legt alleen een aanvraag vast in schema
`backup`. Daarvoor krijgt `aimm_app` alleen leesrecht op dat schema en `INSERT` op de
kolommen `kind` en `file` van `backup.jobs`; dumpen, herstellen en de back-upmap blijven
buiten de API.

| Punt | Commando | Exit | Log |
|---|---|---|---|
| Laag 1 op `0d2a4d7` | `sh scripts/check.sh` | 0 | terminal (`LAAG 1 GESLAAGD`) |
| Back-up automatisch (stap 5) en via het menu (stap 7) | `sh scripts/verify-backup.sh` | 0 | `artifacts/verify-backup-20261101T151042Z.log`, `…-back-up.png` |
| Rotatie: 30 eigen bestanden + 1, de oudste weg, vier vreemde bestanden blijven (stap 8) | idem | 0 | idem |
| Herstel via het menu; data gelijk aan de back-up; `pre-restore` bevat de stand van vóór herstel (stap 9); mislukt herstel laat de data staan (stap 10) | idem | 0 | idem, `…-herstel.png` |
| Niet-main: volume `backups`; met `AIMM_BACKUP_DIR` weigert de dienst en blijft de testmap leeg (stappen 5 en 6) | idem | 0 | idem |
| Rechten `aimm_app` op schema `backup` (stap 4) | idem | 0 | idem |
| Fase 1 na de refactor | `sh scripts/verify-1b.sh` | 0 | `artifacts/verify-1b-20261101T151144Z.log` |

Daarnaast handmatig in de eigen worktree-instantie: herstel van de oudste van 30
back-ups slaagt; die wordt pas na het herstel weggeroteerd.

### Geen bind-mounts van projectbestanden (Claude, 1 november)

Besluit van Erwin: de agent-Engine krijgt geen hostpaden van projecten meer. Daarom:
`docker/db-init.sh` zit in de image `<project>-db` (`docker/db.Dockerfile`, stage `db`;
de back-upimage is daar stage `backup`). De lockfilecontrole is de build-stap
`lockcheck` in beide Dockerfiles, zonder `-v`. Main schrijft back-ups naar
`AIMM_BACKUP_DIR=/srv/aimm-backups`; worktrees en verify gebruiken het volume
`backups`. De rotatie blijft in `docker/backup.sh`. De weigertoets van verify-backup
zet `AIMM_BACKUP_DIR` alleen in de omgeving van de container en mount niets.

Uitgevoerd vanaf de host met `DOCKER_HOST` naar de agent-Engine; laag 1 in de
PromptManager-runner (`docker exec -u appuser promptmanager-pma_queue-1`).

| Punt | Commando | Exit | Log |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` | 0 | `artifacts/check-nobind.log` |
| `docker compose config`: zonder `AIMM_BACKUP_DIR` alleen de volumes `db-data` en `backups`; met `/srv/aimm-backups` precies één bind-mount op `/backups` (stap 2); niet-main weigert, `/backups` ongewijzigd (stap 7); rest van de back-up zoals hierboven | `sh scripts/verify-backup.sh` | 0 | `artifacts/verify-backup-20261101T170859Z.log` |
| Lockfiles via `lockcheck` (`Resolved 43 packages`, pnpm `Done`); `db` alleen `volume:…_db-data:/var/lib/postgresql`; rollen uit de image; `api`/`web` 0 mounts | `sh scripts/verify-1b.sh` | 0 | `artifacts/verify-1b-20261101T171015Z.log` |
| `lockcheck` faalt bij een manifest dat niet bij de lock past (kopie met extra dependency) | `docker build --target lockcheck` per Dockerfile | 1 en 1 | terminal |

### Review: containerroot en schemaversie bij herstel (Claude, 1 november)

Naar aanleiding van Erwins review. `backup` draait als containerroot met `cap_drop: ALL`:
op de rootless agent-Engine is dat `pma-docker`, de eigenaar van `/srv/aimm-backups`
(UID 999 was daar een sub-UID). De image maakt `/backups` als root met modus 700. Een
volume van een andere eigenaar weigert de dienst met een melding (schrijfproef bij de
start). Herstel van een back-up met een andere Alembic-versie dan de database weigert
`docker/backup.sh` vóór enige wijziging, en het menu toont de melding. Een bestand zonder
leesbare versie wordt ook geweigerd. Een mislukt herstel test verify-backup nu met een
geldige back-up die een afhankelijke view laat falen. Een leeg bestand kan die test niet
meer dienen, want dat wordt al vooraf geweigerd.

| Punt | Commando | Exit | Log |
|---|---|---|---|
| Laag 1 | `sh scripts/check.sh` (runner) | 0 | `artifacts/check-root-version.log` |
| `backup`: UID 0, `CapEff` 0, `/backups` `0 700`, dump `0 644` (stap 6); andere schemaversie (back-up 0002, database 0003) geweigerd in het menu, data, versie en back-ups ongewijzigd (stap 11, `…-weigering.png`); onleesbaar bestand geweigerd (stap 12); mislukt herstel teruggedraaid, view nog aanwezig (stap 13) | `sh scripts/verify-backup.sh` | 0 | `artifacts/verify-backup-20261101T173515Z.log` |

`verify-1b.sh` is na deze review niet opnieuw gedraaid: het start `backup` niet, en de
rest van compose en de images is ongewijzigd sinds de run van 17:10.

Open punten:

- `/srv/aimm-backups` bestaat nog niet, op de host noch in de agent-Engine (`bind
  source path does not exist`). De map moet van `pma-docker` zijn; schrijven door main
  is daarom niet getoetst.
- Na de merge: `AIMM_BACKUP_DIR=/srv/aimm-backups` in de `.env` van main zetten en
  aimm-dev bijwerken, ook `db` naar de image `aimm-dev-db` (README:
  [Back-up en herstel](../README.md#back-up-en-herstel)).
- Een `backups`-volume van een bestaande worktree-instantie (eigenaar 999) is niet meer
  schrijfbaar; de dienst weigert dan met een melding (README: Probleemdiagnose). Dat
  geldt ook voor de eigen instantie van deze worktree (`aimm-aimm-db-backup-e98d`).
  Main heeft nog geen `backups`-volume.

### Review db-backup (Claude, claude.ai)

Uitgevoerd door Erwins reviewer in claude.ai, op aangeven van Erwin; vastgelegd door de
bouwer.

PASS op de code (t/m `34edd54`). Toegang, rechten van `aimm_app`, rotatie, weigering bij
een andere schemaversie, herstel in één transactie en het ontbreken van bind-mounts van
projectpaden zijn in de bron gecontroleerd. Kanttekeningen: `aimm_app` kan ook `daily`
aanvragen (onschuldig); `backup.sh` niet verder laten groeien; de e2e-image per worktree
blijft groot. Controles door de bouwer vóór de merge.

### Controles na de review en vóór de merge (Claude, 1 november)

Alles op `2334bcc` (reviewcommit 18:18:52Z), vóór de merge `fb707d2` (18:35:46Z). Een
eerste verify-ronde faalde op een volle agent-Engine (`no space left on device`) en
daarna op een handmatige prune halverwege de run; geen codefout.

| Controle | Exit | Log (in `artifacts/` van main) |
|---|---|---|
| `sh scripts/check.sh` (runner, 18:19Z) | 0 | `check-premerge.log` |
| `sh scripts/verify-1b.sh` (18:30–18:34Z) | 0 | `verify-1b-20261101T183046Z.log` |
| `sh scripts/verify-backup.sh` (18:34–18:35Z) | 0 | `verify-backup-20261101T183412Z.log` |
| Branch-CI "Controle" | success | run 41335978957 |

Na de merge: `check.sh` op main exit 0 (`check-main.log`), CI van main success (run
41337486461, `7ea6f69`). aimm-dev bijgewerkt zonder `AIMM_BACKUP_DIR`: migratie
`0002 -> 0003`, readiness 200, seeddata aanwezig, `backup` maakte
`aimm-20261101T183846Z-daily.dump` in het volume `aimm-dev_backups`
(`aimm-dev-update-20261101.log`).

### Main schrijft naar `/srv/aimm-backups` (Claude, 1 november)

`/srv/aimm-backups` bestond al op de host van de agent-Engine: leeg, in een container
eigenaar UID 0 (`pma-docker`). `AIMM_BACKUP_DIR=/srv/aimm-backups` in de `.env` van main
gezet; alleen `backup` opnieuw aangemaakt.

| Stap | Commando | Exit | Uitkomst |
|---|---|---|---|
| Dienst opnieuw | `docker compose up -d --force-recreate --wait backup` | 0 | bind-mount `/srv/aimm-backups:/backups`; `Database bereikbaar` |
| Handmatige back-up via de API (`POST /api/v1/backups`, Bearer, als het menu) | Python in `api` | 0 | 202, aanvraag 2 `succeeded`: `aimm-20261101T195948Z-manual.dump`, 8737 bytes; ook in `GET` |
| Bestand in de map | `docker compose exec backup ls -ln /backups` | 0 | eigenaar UID 0, dienst `uid=0`; ook zichtbaar via een losse bind-mount van de hostmap |
| Oud volume weg | `docker volume rm aimm-dev_backups` | 0 | bevatte alleen `aimm-20261101T183846Z-daily.dump` van vandaag |

Logboek: `docker compose logs backup` (terminal). De dagelijkse back-up van vandaag was
al geslaagd, dus de eerste `daily` in de nieuwe map volgt op 2 november (UTC).
