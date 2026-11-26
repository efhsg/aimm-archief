#!/bin/sh
# Werkerdatabases voor de parallelle integratietests op een bestaand testvolume.
# docker/db-init.sh maakt aimm_test_gw0 t/m aimm_test_gw3 alleen bij een nieuw volume;
# dit script maakt op een bestaand volume alleen de ontbrekende, als migratierol, met
# eigenaar aimm_test en de effectieve ACL van aimm_test (geen rechten voor PUBLIC, geen
# CONNECT voor aimm_app); effectief betekent per ontvanger en privilege samengevoegd
# over alle grantors, met grant option als één toekenning die geeft. Een ontbrekende
# ontstaat eerst onbereikbaar onder een vrije werknaam van deze aanroep, <naam>_w<token>;
# één transactie geeft haar de rechten, eist eigenaar en rechten, opent haar en geeft
# haar dan pas de definitieve naam. Alleen een database die deze aanroep zelf aanmaakte
# krijgt een definitieve naam. Een onderbroken aanroep laat hooguit een onbereikbare
# werknaam achter; een nieuwe aanroep gebruikt een eigen werknaam en laat die oude, net
# als elke andere bestaande database (ook een bewust gesloten werkerdatabase), rollen en
# lidmaatschappen ongemoeid; herhalen wijzigt niets.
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
-- Een vrije werknaam per aanroep: een willekeurig token. Bestaat de werknaam toch al, dan
-- faalt CREATE DATABASE en stopt de aanroep vóór rechten, openen of hernoemen.
SELECT 'w' || substr(md5(random()::text || clock_timestamp()::text || pg_backend_pid()), 1, 16) AS token
\gset
-- Een ontbrekende werkerdatabase ontstaat onder de werknaam van deze aanroep, onbereikbaar:
-- zonder ALLOW_CONNECTIONS kan niemand verbinden, ook niet via de standaardrechten van PUBLIC.
SELECT format('CREATE DATABASE %I OWNER aimm_test ALLOW_CONNECTIONS false', name || '_' || :'token')
FROM unnest(ARRAY['aimm_test_gw0', 'aimm_test_gw1', 'aimm_test_gw2', 'aimm_test_gw3']) AS name
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = name)
\gexec
-- Alleen de werknamen van deze aanroep krijgen in één transactie de effectieve ACL van
-- aimm_test, zonder rechten voor PUBLIC en zonder CONNECT voor aimm_app. Pas als eigenaar
-- en rechten kloppen gaan verbindingen open en volgt de definitieve naam. Een onderbreking
-- laat de werknaam onbereikbaar staan.
BEGIN;
CREATE TEMPORARY TABLE target ON COMMIT DROP AS
    SELECT d.datname, w.name
    FROM unnest(ARRAY['aimm_test_gw0', 'aimm_test_gw1', 'aimm_test_gw2', 'aimm_test_gw3']) AS w(name)
    JOIN pg_database d ON d.datname = w.name || '_' || :'token'
    WHERE NOT d.datallowconn AND NOT EXISTS (SELECT FROM pg_database e WHERE e.datname = w.name);
-- Effectieve ACL van een database: per ontvanger en privilege één regel, met grant option
-- als één van de toekenningen (van welke grantor ook) die geeft. Dezelfde vergelijking
-- geldt voor aimm_test en voor de nieuwe werkerdatabase vóór het openen.
CREATE FUNCTION pg_temp.effective_acl(oid)
RETURNS TABLE (grantee oid, privilege_type text, is_grantable boolean) LANGUAGE sql STABLE AS $f$
    SELECT a.grantee, a.privilege_type, bool_or(a.is_grantable)
    FROM pg_database d, aclexplode(coalesce(d.datacl, acldefault('d', d.datdba))) a
    WHERE d.oid = $1
    GROUP BY a.grantee, a.privilege_type
$f$;
CREATE TEMPORARY TABLE source_acl ON COMMIT DROP AS
    SELECT a.*
    FROM pg_database d, pg_temp.effective_acl(d.oid) a
    WHERE d.datname = 'aimm_test'
      AND a.grantee <> 0
      AND NOT (a.grantee = 'aimm_app'::regrole AND a.privilege_type = 'CONNECT');
-- Als superuser verleent en intrekt de migratierol namens de eigenaar aimm_test. Alles wat
-- er nu staat (standaard: eigenaar en PUBLIC) gaat eruit.
SELECT sql FROM (
    SELECT DISTINCT 1 AS step, t.datname, format('REVOKE ALL ON DATABASE %I FROM %s CASCADE', t.datname,
        CASE a.grantee WHEN 0 THEN 'PUBLIC' ELSE a.grantee::regrole::text END) AS sql
    FROM target t JOIN pg_database d USING (datname),
         aclexplode(coalesce(d.datacl, acldefault('d', d.datdba))) a
    UNION ALL
    SELECT 2, t.datname, format('GRANT %s ON DATABASE %I TO %s%s', s.privilege_type, t.datname,
        s.grantee::regrole::text, CASE WHEN s.is_grantable THEN ' WITH GRANT OPTION' ELSE '' END)
    FROM target t, source_acl s
) statement ORDER BY datname, step, sql
\gexec
-- Eigenaar en rechten moeten kloppen vóór de database open gaat.
DO $$ BEGIN
    IF EXISTS (
        SELECT FROM target t JOIN pg_database d USING (datname)
        WHERE d.datdba <> 'aimm_test'::regrole OR d.datallowconn OR EXISTS (
            (SELECT * FROM pg_temp.effective_acl(d.oid) EXCEPT SELECT * FROM source_acl)
            UNION ALL
            (SELECT * FROM source_acl EXCEPT SELECT * FROM pg_temp.effective_acl(d.oid)))
    ) THEN
        RAISE EXCEPTION 'eigenaar of rechten van een nieuwe werkerdatabase wijken af; niets geopend';
    END IF;
END $$;
SELECT sql FROM (
    SELECT 1 AS step, datname, format('ALTER DATABASE %I WITH ALLOW_CONNECTIONS true', datname) AS sql
    FROM target
    UNION ALL
    SELECT 2, datname, format('ALTER DATABASE %I RENAME TO %I', datname, name)
    FROM target
) statement ORDER BY datname, step
\gexec
COMMIT;
\pset tuples_only on
SELECT 'Werkerdatabase ' || datname || ' aanwezig' FROM pg_database
WHERE datname LIKE 'aimm\_test\_gw_' ORDER BY datname;
SQL
