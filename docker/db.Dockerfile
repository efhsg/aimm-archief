# syntax=docker/dockerfile:1
# PostgreSQL-images van dit project, zonder bind-mounts: wat de container nodig heeft
# zit in de image. Buildcontext: de worktree-root (zie .dockerignore).

# Database (`db`): de officiële image met docker/db-init.sh, dat de entrypoint alleen
# bij een nieuw volume inleest (geen uitvoerbit: wordt ingelezen, niet uitgevoerd).
FROM postgres:18.6-trixie AS db
COPY --chmod=644 docker/db-init.sh /docker-entrypoint-initdb.d/10-aimm-roles.sh

# Back-updienst (`backup`): pg_dump en pg_restore uit dezelfde PostgreSQL-versie, en
# docker/backup.sh.
FROM postgres:18.6-trixie AS backup
# Een nieuw volume op /backups neemt deze eigenaar over; de dienst draait als postgres.
RUN install -d -o postgres -g postgres -m 750 /backups
COPY --chmod=755 docker/backup.sh /usr/local/bin/aimm-backup
USER postgres
ENTRYPOINT []
CMD ["aimm-backup"]
