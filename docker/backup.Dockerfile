# syntax=docker/dockerfile:1
# Back-updienst: pg_dump en pg_restore uit dezelfde PostgreSQL-versie als `db`, en
# docker/backup.sh. Buildcontext: de worktree-root (zie .dockerignore).
FROM postgres:18.6-trixie
# Een nieuw volume op /backups neemt deze eigenaar over; de dienst draait als postgres.
RUN install -d -o postgres -g postgres -m 750 /backups
COPY --chmod=755 docker/backup.sh /usr/local/bin/aimm-backup
USER postgres
ENTRYPOINT []
CMD ["aimm-backup"]
