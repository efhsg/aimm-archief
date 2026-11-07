# Eenmalig bij een nieuw databasevolume: de officiële postgres-entrypoint leest dit
# bestand in (in de db-image op /docker-entrypoint-initdb.d/, zie docker/db.Dockerfile).
#   aimm_app   applicatierol van api en seed: geen superuser, geen migratierechten
#              (eigenaar van de tabellen blijft POSTGRES_USER, de migratierol);
#              de rechten per tabel geeft de migratie.
#   aimm_test  eigenaar van de aparte testdatabase aimm_test, voor integratietests.
# Elke rol mag alleen verbinden met zijn eigen database.
#
# Alleen in een geïsoleerde testomgeving (AIMM_DB_TEST_AS_APP=1; docker/setup-env.sh zet
# dat nooit in de .env van main, dus nooit voor aimm-dev): aimm_test mag met SET ROLE
# omschakelen naar aimm_app, zodat een integratietest code met de productierechten
# draait. Zonder overerving (INHERIT FALSE) en zonder ADMIN: aimm_test krijgt zelf geen
# apprechten, dus ook geen CONNECT op de applicatiedatabase. Een lidmaatschap geldt voor
# de hele instantie; vandaar alleen in een eigen, wegwerpbare instantie.
case ${AIMM_DB_TEST_AS_APP:-} in
    1) test_as_app=true ;;
    '' | 0) test_as_app=false ;;
    *) echo "AIMM_DB_TEST_AS_APP moet 1, 0 of leeg zijn" >&2; exit 1 ;;
esac
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
    -v app_db="$POSTGRES_DB" \
    -v test_as_app="$test_as_app" \
    -v app_password="$AIMM_DB_APP_PASSWORD" \
    -v test_password="$AIMM_DB_TEST_PASSWORD" <<'SQL'
CREATE ROLE aimm_app LOGIN PASSWORD :'app_password'
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
CREATE ROLE aimm_test LOGIN PASSWORD :'test_password'
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
REVOKE ALL ON DATABASE :"app_db" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"app_db" TO aimm_app;
CREATE DATABASE aimm_test OWNER aimm_test;
REVOKE ALL ON DATABASE aimm_test FROM PUBLIC;
GRANT CONNECT, TEMPORARY ON DATABASE aimm_test TO aimm_test;
\if :test_as_app
GRANT aimm_app TO aimm_test WITH ADMIN FALSE, INHERIT FALSE, SET TRUE;
\endif
SQL
