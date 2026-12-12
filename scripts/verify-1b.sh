#!/bin/sh
# Laag-2-verificatie van fase 1 (stap 1a en 1b): de kern van de gebouwde stack in één
# doorloop. Migreren op een lege database, rollen, toegang via de proxy van web (sleutel,
# host-only cookie en Origin; private origin en lokaal vertrouwen), seeden zonder dubbel effect en zonder overschrijven,
# persistentie na down en up, alleen web en db op een hostpoort van 127.0.0.1, alleen de
# eigen volumes, en geen geheimen in de omgeving van web of in logs. Stopt bij de eerste
# afwijking (exit 1).
# Werkt op de host en in de PromptManager-runner (DOCKER_HOST naar de agent-Engine).
# HTTP-controles lopen daarom binnen het stacknetwerk: de runner bereikt 127.0.0.1
# van de host niet. Alle uitvoer gaat met tijdstempels naar
# artifacts/verify-1b-<UTC>.log; bij een afwijking komen `docker compose ps -a` en
# `docker compose logs` erbij. Geheimen komen niet in het log.
#
# Gebruik vanuit de repository-root:
#   sh scripts/verify-1b.sh              standaard: images met buildcache (snel; geen
#                                        bewijs van een schone installatie)
#   sh scripts/verify-1b.sh --no-cache   schone proef: alle images zonder buildcache
#
# De doorloop draait in een eigen wegwerpproject (scripts/verify-lib.sh) met een eigen
# env-bestand, eigen geheimen en een eigen poortpaar. De .env, containers en het volume
# van de werkinstantie (aimm-dev of een worktree) worden niet gelezen of aangeraakt; na
# afloop ruimt het script alles van het wegwerpproject op.
set -u

case ${1:-} in
    "") no_cache= ;;
    --no-cache) no_cache=--no-cache ;;
    *)
        echo "Gebruik: sh scripts/verify-1b.sh [--no-cache]" >&2
        exit 2
        ;;
esac

verify_name=verify-1b
# shellcheck source=scripts/verify-lib.sh
. "$(dirname "$0")/verify-lib.sh"

port_bindings() {
    docker inspect -f '{{range $p, $b := .HostConfig.PortBindings}}{{range $b}}{{.HostIp}}:{{.HostPort}}->{{$p}} {{end}}{{end}}' "$(container "$1")"
}

# SQL als migratierol in de db-container; uitvoer zonder opmaak.
db_sql() { must dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "$1"; }

value() { tr -d '\r' <"$out"; }

# psql als rol $1 (aimm_app of aimm_test) met het eigen wachtwoord, op database $2
# (app: de applicatiedatabase); `run`, zodat een weigering te controleren is. Een
# SQL-fout toont alleen de SQLSTATE.
role_sql() {
    run dc exec -T db sh -c 'case $1 in aimm_app) PGPASSWORD=$AIMM_DB_APP_PASSWORD ;; *) PGPASSWORD=$AIMM_DB_TEST_PASSWORD ;; esac
        [ "$2" = app ] && set -- "$1" "$POSTGRES_DB" "$3"
        PGPASSWORD=$PGPASSWORD psql -X -h 127.0.0.1 -U "$1" -d "$2" -v ON_ERROR_STOP=1 -v VERBOSITY=sqlstate -Atc "$3"' sh "$@"
}

# API-verzoek via web, als client in het stacknetwerk: een wegwerpcontainer van de
# web-image met scripts/http-check.mjs via stdin. Sleutel en cookie gaan alleen via de
# omgeving mee (-e zonder waarde) en komen niet in het log.
api_call() {
    say "\$ api $*"
    { dc run --rm -T --no-deps -e AIMM_KEY -e AIMM_COOKIE web node --input-type=module - "$@" \
        <"$root/scripts/http-check.mjs" 2>&1; echo $? >"$rc_file"; } | tee "$out" | stamp
    rc=$(cat "$rc_file")
    say "  exit $rc"
    [ "$rc" -eq 0 ] || fail "geen HTTP-antwoord voor: $*"
}

# Ontgrendelen via web met Origin $1 en de sleutel; de sessiecookie (als die er is) gaat
# naar AIMM_COOKIE en niet in het log.
unlock() {
    say "\$ api $web/api/v1/auth/unlock --method POST --origin $1 --key-body --token-out"
    dc run --rm -T --no-deps -e AIMM_KEY web node --input-type=module - \
        "$web/api/v1/auth/unlock" --method POST --origin "$1" --key-body --token-out \
        <"$root/scripts/http-check.mjs" >"$out" 2>&1 || fail "geen HTTP-antwoord bij ontgrendelen"
    AIMM_COOKIE=$(sed -n 's/^TOKEN //p' "$out")
    export AIMM_COOKIE
    sed -i '/^TOKEN /d' "$out"
    stamp <"$out"
}

say "AIMM verificatie fase 1 (1a en 1b), ${no_cache:-met buildcache}; log: $log"

source_commit start

begin "Wegwerpproject: eigen env-bestand, projectnaam, web- en databasepoort"
create_project

begin "Images bouwen (er draait geen database of API)"
# migrate gebruikt de image van api.
must dc build $no_cache db api web

begin "Migreren op een lege database tot de head"
must dc up -d --wait --wait-timeout 120 db
must dc run --rm -T migrate
must dc run --rm -T migrate alembic heads
head=$(value | sed -n 's/^\([0-9A-Za-z_]*\) (head)$/\1/p')
[ -n "$head" ] || fail "geen head-revisie gevonden"
db_sql "SELECT version_num FROM public.alembic_version"
[ "$(value)" = "$head" ] || fail "database staat niet op head $head"

begin "Tweede migratie: zelfde schemaversie"
must dc run --rm -T migrate
db_sql "SELECT version_num FROM public.alembic_version"
[ "$(value)" = "$head" ] || fail "schemaversie gewijzigd door een tweede migratie"

begin "Rollen: applicatierol zonder superuser- of migratierechten, testdatabase apart"
# Wachtwoorden blijven in de db-container (omgeving); het log toont alleen namen.
db_sql "SELECT rolname, rolsuper, rolcreatedb, rolcreaterole FROM pg_roles WHERE rolname IN ('aimm_app', 'aimm_test') ORDER BY rolname"
[ "$(value | tr '\n' ' ')" = "aimm_app|f|f|f aimm_test|f|f|f " ] || fail "aimm_app of aimm_test heeft beheerrechten"
db_sql "SELECT DISTINCT tableowner FROM pg_tables WHERE schemaname = 'securities'"
[ "$(value)" = "$(env_value POSTGRES_USER)" ] || fail "tabellen in securities zijn niet van de migratierol"
role_sql aimm_app app "SELECT count(*) FROM securities.securities" || fail "aimm_app kan de applicatiedatabase niet lezen"
role_sql aimm_app app "CREATE TABLE securities.verboden (id int)" && fail "aimm_app mag een tabel aanmaken"
expect "42501"
role_sql aimm_app aimm_test "SELECT 1" && fail "aimm_app kan verbinden met de testdatabase"
role_sql aimm_test aimm_test "SELECT 1" || fail "aimm_test kan de testdatabase niet bereiken"
role_sql aimm_test app "SELECT 1" && fail "aimm_test kan verbinden met de applicatiedatabase"

begin "Werkerdatabases: eigenaar en ACL van aimm_test, lidmaatschap met vlaggen, geen kruisverbinding"
# Testdatabase en vier werkerdatabases: eigenaar aimm_test, alleen aimm_test CONNECT en
# TEMPORARY, niets voor PUBLIC of aimm_app.
db_sql "SELECT datname, pg_get_userbyid(datdba), datacl::text, has_database_privilege('public', oid, 'CONNECT'), has_database_privilege('aimm_app', oid, 'CONNECT'), has_database_privilege('aimm_test', oid, 'CONNECT') FROM pg_database WHERE datname LIKE 'aimm\\_test%' ORDER BY datname"
expected=
for database in aimm_test aimm_test_gw0 aimm_test_gw1 aimm_test_gw2 aimm_test_gw3; do
    expected="$expected$database|aimm_test|{aimm_test=CTc/aimm_test}|f|f|t "
done
[ "$(value | tr '\n' ' ')" = "$expected" ] || fail "testdatabases wijken af van eigenaar en ACL van aimm_test"
db_sql "SELECT r.rolname, m.rolname, a.admin_option, a.inherit_option, a.set_option FROM pg_auth_members a JOIN pg_roles r ON r.oid = a.roleid JOIN pg_roles m ON m.oid = a.member WHERE 'aimm_app' IN (r.rolname, m.rolname) OR 'aimm_test' IN (r.rolname, m.rolname)"
[ "$(value)" = "aimm_app|aimm_test|f|f|t" ] || fail "lidmaatschap van aimm_test in aimm_app wijkt af (verwacht INHERIT FALSE, ADMIN FALSE, SET TRUE)"
for database in aimm_test_gw0 aimm_test_gw1 aimm_test_gw2 aimm_test_gw3; do
    role_sql aimm_test "$database" "SELECT current_database() || ' ' || current_user" || fail "aimm_test kan $database niet bereiken"
    expect "$database aimm_test"
    role_sql aimm_app "$database" "SELECT 1" && fail "aimm_app kan verbinden met $database"
done

begin "Nagebootste aimm-dev-initialisatie (AIMM_DB_TEST_AS_APP=0) maakt geen werkerdatabases"
# Een losse container van dezelfde db-image met een eigen anoniem volume en
# wegwerpwaarden, niet het volume of de .env van aimm-dev.
simulated="$project-aimm-dev-init"
must docker run -d --name "$simulated" --label "nl.aimm.verify=$project" --user postgres \
    -e POSTGRES_USER=aimm -e POSTGRES_PASSWORD=nagebootst -e POSTGRES_DB=aimm \
    -e AIMM_DB_APP_PASSWORD=nagebootst -e AIMM_DB_TEST_PASSWORD=nagebootst \
    -e AIMM_COMPOSE_PROJECT=aimm-dev -e AIMM_DB_TEST_AS_APP=0 "$project-db"
claim_volume "$simulated"
deadline=$(($(date +%s) + 60))
until docker exec "$simulated" pg_isready -h 127.0.0.1 -U aimm -d aimm >/dev/null 2>&1; do
    [ "$(date +%s)" -lt "$deadline" ] || fail "nagebootste aimm-dev-database werd niet gereed"
    sleep 1
done
must docker exec "$simulated" psql -X -U aimm -d aimm -Atc "SELECT count(*) FILTER (WHERE datname LIKE 'aimm\\_test\\_gw%'), count(*) FILTER (WHERE datname = 'aimm_test') FROM pg_database"
[ "$(value)" = "0|1" ] || fail "nagebootste aimm-dev-initialisatie maakte werkerdatabases"
must docker rm -fv "$simulated"

begin "web en api starten (lege database)"
must dc up -d --wait --wait-timeout 180 web api

begin "Alleen web en db op een hostpoort, uitsluitend 127.0.0.1; alleen eigen volumes; web zonder sleutel of database-URL"
services=$(dc ps --services)
for service in db api web; do
    printf '%s\n' "$services" | grep -qx "$service" || fail "$service draait niet"
done
for service in $services; do
    bindings=$(port_bindings "$service")
    say "Poortbinding $service: '$bindings'"
    case $service in
        web) expected="127.0.0.1:$port->3000/tcp " ;;
        db) expected="127.0.0.1:$db_port->5432/tcp " ;;
        *) expected= ;;
    esac
    [ "$bindings" = "$expected" ] || fail "$service: poortbinding '$bindings', verwacht '$expected'"
done
# Alleen de eigen volumes: api het eigen lege Codex-loginvolume en het documentvolume
# (schrijfbaar), db het databasevolume; web zonder mounts. docker/db-init.sh zit in de
# image (geen bind-mount).
for check in "api:volume:${project}-codex:/data/codex:rw=true volume:${project}_documents:/data/documents:rw=true " \
    "db:volume:${project}_db-data:/var/lib/postgresql:rw=true " "web:"; do
    service=${check%%:*}
    mounts=$(docker inspect -f '{{range .Mounts}}{{.Type}}:{{.Name}}:{{.Destination}}:rw={{.RW}} {{end}}' "$(container "$service")")
    say "Mounts $service: '$mounts'"
    [ "$mounts" = "${check#*:}" ] || fail "$service: mounts '$mounts', verwacht '${check#*:}'"
done
must dc exec -T web sh -c 'env | cut -d= -f1 | sort'
expect_not "AIMM_API_KEY"
expect_not "DATABASE_URL"

begin "Seeden, twee keer: één effect met dezelfde identiteit"
must dc run --rm -T api aimm seed
db_sql "SELECT id FROM securities.securities"
security_id=$(value)
case $security_id in *[!0-9a-f-]* | "") fail "verwacht precies één effect na de seed" ;; esac
must dc run --rm -T api aimm seed
db_sql "SELECT id FROM securities.securities"
[ "$(value)" = "$security_id" ] || fail "herhaald seeden gaf een ander of tweede effect"
say "Seed-id $security_id is na herhalen gelijk"
detail="$web/api/v1/securities/$security_id"

begin "Toegang via web: zonder sleutel 401, vreemde Origin 403, host-only cookie, sleutel en cookie 200"
api_call "$web/api/v1/securities"
expect_status 401
unlock http://evil.localhost:8504
expect_status 403
[ -z "$AIMM_COOKIE" ] || fail "sessiecookie bij een vreemde Origin"
unlock "$origin"
expect_status 204
[ -n "$AIMM_COOKIE" ] || fail "geen sessiecookie na ontgrendelen"
# Via de proxy: host-only (geen Domain), HttpOnly, SameSite=Strict, alleen voor de API.
grep -qi '^COOKIE-ATTR domain' "$out" && fail "sessiecookie met Domain-attribuut (niet host-only)"
grep -qi '^COOKIE-ATTR secure$' "$out" && fail "sessiecookie met Secure op een http-origin"
for attribute in httponly samesite=strict path=/api/v1; do
    grep -qix "COOKIE-ATTR $attribute" "$out" || fail "sessiecookie zonder $attribute"
done
api_call "$web/api/v1/securities" --auth cookie
expect_status 200
api_call "$web/api/v1/securities" --auth bearer
expect_status 200
api_call "$detail" --method PATCH --auth cookie --origin http://evil.localhost:8504 --json '{"name": "Van elders"}'
expect_status 403
api_call "$detail" --method PATCH --auth cookie --origin "$origin" --json '{"name": "Hernoemd via verify"}'
expect_status 200
db_sql "SELECT name FROM securities.securities WHERE id = '$security_id'"
[ "$(value)" = "Hernoemd via verify" ] || fail "de wijziging met cookie en Origin is niet opgeslagen"

begin "Private origin en lokaal vertrouwen: Secure alleen via de private origin, via een ingang de sleutel"
# Een ingang (tailscale serve) zet X-Forwarded-For; web geeft die door aan de API.
private_origin=https://aimm.example.com:8444
printf 'AIMM_LOCAL_TRUST=1\nAIMM_PRIVATE_ORIGIN=%s\n' "$private_origin" >>"$env_file"
must dc up -d --wait --wait-timeout 180 api
unlock https://evil.example.com
expect_status 403
unlock "$private_origin"
expect_status 204
grep -qix 'COOKIE-ATTR secure' "$out" || fail "sessiecookie zonder Secure via de private origin"
# Als laatste: de cookie van de lokale origin blijft voor de logcontrole.
unlock "$origin"
expect_status 204
grep -qix 'COOKIE-ATTR secure' "$out" && fail "sessiecookie met Secure via de lokale origin"
local_headers="--header Host:${origin#http://} --header Sec-Fetch-Site:same-origin"
# shellcheck disable=SC2086 # bewust gesplitst: losse opties zonder spaties
api_call "$web/api/v1/securities" $local_headers
expect_status 200
# shellcheck disable=SC2086
api_call "$web/api/v1/securities" $local_headers --header X-Forwarded-For:100.64.0.7
expect_status 401

begin "Opnieuw seeden overschrijft de gewijzigde naam niet"
must dc run --rm -T api aimm seed
db_sql "SELECT id || ' ' || name FROM securities.securities"
[ "$(value)" = "$security_id Hernoemd via verify" ] || fail "seed overschreef de naam of maakte een tweede effect"

begin "Persistentie na down en up"
must dc down
must dc up -d --wait --wait-timeout 180 web api
api_call "$detail" --auth bearer --field name
expect_status 200
[ "$(sed -n 's/^FIELD //p' "$out")" = "Hernoemd via verify" ] || fail "de API geeft na down en up een andere naam"
db_sql "SELECT count(*) FROM securities.securities"
[ "$(value)" = 1 ] || fail "na down en up niet precies één effect"

begin "Geen geheimen in logs"
dc logs --no-color >"$out" 2>&1
for name in AIMM_API_KEY POSTGRES_PASSWORD AIMM_DB_APP_PASSWORD AIMM_DB_TEST_PASSWORD; do
    value=$(env_value "$name")
    if grep -qF -- "$value" "$out" || grep -qF -- "$value" "$log"; then
        fail_without_logs "de waarde van $name staat in de containerlogs of in dit log"
    fi
done
if grep -qF -- "$AIMM_COOKIE" "$out" || grep -qF -- "$AIMM_COOKIE" "$log"; then
    fail_without_logs "de sessiecookie staat in de containerlogs of in dit log"
fi
say "Sleutel, wachtwoorden en sessiecookie staan niet in de containerlogs of in dit log"

source_commit end
say "ALLE CONTROLES GESLAAGD"
