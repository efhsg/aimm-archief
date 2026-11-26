#!/bin/sh
# Werkerdatabases voor de parallelle integratietests op een bestaand testvolume.
# docker/db-init.sh maakt aimm_test_gw0 t/m aimm_test_gw3 alleen bij een nieuw volume;
# dit script maakt op een bestaand volume alleen de ontbrekende, als migratierol, met
# eigenaar aimm_test en de effectieve ACL van aimm_test (geen rechten voor PUBLIC, geen
# CONNECT voor aimm_app). Een ontbrekende ontstaat eerst onder de eigen werknaam
# <naam>_onvoltooid, onbereikbaar; één transactie geeft haar de rechten, opent haar en
# geeft haar de definitieve naam. Een onderbroken aanroep laat alleen zo'n werknaam
# achter; de volgende maakt die af. Bestaande werkerdatabases (ook een bewust gesloten),
# rollen en lidmaatschappen blijven ongemoeid; herhalen wijzigt niets.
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
-- Een ontbrekende werkerdatabase ontstaat onder haar werknaam, onbereikbaar: zonder
-- ALLOW_CONNECTIONS kan niemand verbinden, ook niet via de standaardrechten van PUBLIC.
-- Een werknaam van een onderbroken aanroep blijft staan en wordt hieronder afgemaakt.
SELECT format('CREATE DATABASE %I OWNER aimm_test ALLOW_CONNECTIONS false', name || '_onvoltooid')
FROM unnest(ARRAY['aimm_test_gw0', 'aimm_test_gw1', 'aimm_test_gw2', 'aimm_test_gw3']) AS name
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname IN (name, name || '_onvoltooid'))
\gexec
-- Alleen eigen onvoltooid werk (een werknaam waarvan de werkerdatabase nog ontbreekt)
-- krijgt in één transactie de effectieve ACL van aimm_test, zonder rechten voor PUBLIC
-- en zonder CONNECT voor aimm_app, daarna verbindingen en als laatste de definitieve
-- naam. Een onderbreking laat de werknaam onbereikbaar staan; de volgende aanroep
-- begint opnieuw. Bestaande werkerdatabases komen hier niet in voor.
BEGIN;
WITH target AS (
    SELECT d.datname, w.name
    FROM unnest(ARRAY['aimm_test_gw0', 'aimm_test_gw1', 'aimm_test_gw2', 'aimm_test_gw3']) AS w(name)
    JOIN pg_database d ON d.datname = w.name || '_onvoltooid'
    WHERE NOT EXISTS (SELECT FROM pg_database e WHERE e.datname = w.name)
), current_acl AS (
    -- Alles wat er nu staat (standaard: eigenaar en PUBLIC) gaat eruit.
    SELECT DISTINCT t.datname, a.grantee
    FROM target t JOIN pg_database d USING (datname),
         aclexplode(coalesce(d.datacl, acldefault('d', d.datdba))) a
), source_acl AS (
    SELECT a.grantee, a.privilege_type, a.is_grantable
    FROM pg_database d, aclexplode(coalesce(d.datacl, acldefault('d', d.datdba))) a
    WHERE d.datname = 'aimm_test'
      AND a.grantee <> 0
      AND NOT (a.grantee = 'aimm_app'::regrole AND a.privilege_type = 'CONNECT')
), statement AS (
    -- Als superuser verleent en intrekt de migratierol namens de eigenaar aimm_test.
    SELECT 1 AS step, datname, format('REVOKE ALL ON DATABASE %I FROM %s CASCADE', datname,
        CASE grantee WHEN 0 THEN 'PUBLIC' ELSE grantee::regrole::text END) AS sql
    FROM current_acl
    UNION ALL
    SELECT 2, t.datname, format('GRANT %s ON DATABASE %I TO %s%s', s.privilege_type, t.datname,
        s.grantee::regrole::text, CASE WHEN s.is_grantable THEN ' WITH GRANT OPTION' ELSE '' END)
    FROM target t, source_acl s
    UNION ALL
    SELECT 3, datname, format('ALTER DATABASE %I WITH ALLOW_CONNECTIONS true', datname)
    FROM target
    UNION ALL
    SELECT 4, datname, format('ALTER DATABASE %I RENAME TO %I', datname, name)
    FROM target
)
SELECT sql FROM statement ORDER BY datname, step, sql
\gexec
COMMIT;
\pset tuples_only on
SELECT 'Werkerdatabase ' || datname || ' aanwezig' FROM pg_database
WHERE datname LIKE 'aimm\_test\_gw_' ORDER BY datname;
SQL
