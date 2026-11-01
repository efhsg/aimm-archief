# syntax=docker/dockerfile:1
# PostgreSQL-images van dit project, zonder bind-mounts: wat de container nodig heeft
# zit in de image. Buildcontext: de worktree-root (zie .dockerignore).

# Database (`db`): de officiële image met docker/db-init.sh, dat de entrypoint alleen
# bij een nieuw volume inleest (geen uitvoerbit: wordt ingelezen, niet uitgevoerd).
FROM postgres:18.6-trixie AS db
COPY --chmod=644 docker/db-init.sh /docker-entrypoint-initdb.d/10-aimm-roles.sh

# Back-updienst (`backup`): pg_dump en pg_restore uit dezelfde PostgreSQL-versie, en
# docker/backup.sh. Draait als containerroot zonder capabilities (compose.yaml): op de
# rootless agent-Engine is dat de Engine-gebruiker pma-docker, de eigenaar van de hostmap
# van main; UID 999 (postgres) zou daar een sub-UID zijn. Een nieuw volume op /backups
# neemt deze eigenaar (root, 700) over.
FROM postgres:18.6-trixie AS backup
RUN install -d -m 700 /backups
COPY --chmod=755 docker/backup.sh /usr/local/bin/aimm-backup
USER root
ENTRYPOINT []
CMD ["aimm-backup"]
