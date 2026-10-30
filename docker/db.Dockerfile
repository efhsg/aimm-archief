# syntax=docker/dockerfile:1
# PostgreSQL als UID/GID 1000, zonder root-entrypoint. Een nieuw volume op
# /var/lib/postgresql neemt bij de eerste koppeling deze eigenaar over.
FROM postgres:18.6-trixie
RUN groupmod --gid 1000 postgres \
    && usermod --uid 1000 --gid 1000 postgres \
    && chown -R postgres:postgres /var/lib/postgresql /var/run/postgresql
USER postgres
