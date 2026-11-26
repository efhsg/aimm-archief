#!/bin/sh
# Werkerdatabases voor de parallelle integratietests op een bestaand testvolume.
# docker/db-init.sh maakt aimm_test_gw0 t/m aimm_test_gw3 alleen bij een nieuw volume;
# dit script maakt op een bestaand volume alleen de ontbrekende, als migratierol, met
# eigenaar aimm_test en dezelfde ACL als aimm_test (geen rechten voor PUBLIC). Rollen,
# lidmaatschappen en bestaande databases blijven ongemoeid; herhalen wijzigt niets.
#
# Gebruik vanuit de worktree-root (de db-dienst draait):
#   sh scripts/test-databases.sh [--env-file <bestand>]   standaard .env
#
# Weigert vóór elk databasecontact voor project aimm-dev of een onbekend project (de
# projectgrens van docker/db-init.sh). Psql draait in de db-container via de socket:
# er gaat geen wachtwoord over de opdrachtregel of naar de uitvoer.
# Exit: 0 geslaagd, 1 geweigerd of mislukt, 2 ongeldige aanroep.
set -eu

env_file=.env
case $# in
    0) ;;
    2) [ "$1" = --env-file ] || { echo "Gebruik: sh scripts/test-databases.sh [--env-file <bestand>]" >&2; exit 2; }
       env_file=$2 ;;
    *) echo "Gebruik: sh scripts/test-databases.sh [--env-file <bestand>]" >&2; exit 2 ;;
esac

project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' "$env_file" 2>/dev/null | tail -n 1)
case $project in
    '' | aimm-dev)
        echo "Geweigerd: werkerdatabases alleen in een testomgeving, niet voor project '${project:-onbekend}'; er is geen database benaderd" >&2
        exit 1 ;;
esac

echo "Project $project: ontbrekende werkerdatabases aanmaken"
docker compose -p "$project" --env-file "$env_file" exec -T db \
    sh -c 'psql -X -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
DO $$ BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'aimm_test') THEN
        RAISE EXCEPTION 'rol aimm_test ontbreekt; dit volume heeft geen testrol';
    END IF;
END $$;
-- Gelijk aan docker/db-init.sh.
SELECT format('CREATE DATABASE %I OWNER aimm_test', name),
       format('REVOKE ALL ON DATABASE %I FROM PUBLIC', name),
       format('GRANT CONNECT, TEMPORARY ON DATABASE %I TO aimm_test', name)
FROM unnest(ARRAY['aimm_test_gw0', 'aimm_test_gw1', 'aimm_test_gw2', 'aimm_test_gw3']) AS name
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = name)
\gexec
\pset tuples_only on
SELECT 'Werkerdatabase ' || datname || ' aanwezig' FROM pg_database
WHERE datname LIKE 'aimm\_test\_gw_' ORDER BY datname;
SQL
