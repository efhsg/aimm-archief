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

Open punten:

- `/srv/aimm-backups` bestaat nog niet, op de host noch in de agent-Engine (`bind
  source path does not exist`). De map moet schrijfbaar zijn voor UID 999 in de
  container (op de agent-Engine een subuid van `pma-docker`); schrijven door main is
  daarom niet getoetst.
- Na de merge: `AIMM_BACKUP_DIR=/srv/aimm-backups` in de `.env` van main zetten en
  aimm-dev bijwerken, ook `db` naar de image `aimm-dev-db` (README:
  [Back-up en herstel](../README.md#back-up-en-herstel)).
- Herstel gaat uit van hetzelfde schema als de back-up. Na een latere migratie kan herstel
  van een oudere back-up mislukken (database ongewijzigd) of een migratie vragen.
- Niet aangepast, voor Erwin: MVP-criterium 12 (bronbestanden in de back-up) en F5.5/F6.5
  in het plan van aanpak (sessieopslag en volledige instantie herstellen) wijken af van
  het nieuwe beleid.
- Review door Codex.
