#!/bin/sh
# Laag-2-verificatie van de werkerdatabases voor de parallelle integratietests, in een
# eigen wegwerpproject (scripts/verify-lib.sh). Kern:
# - terugval: bij precies één ontbrekende, onbereikbare of als andere gebruiker
#   verbindende werkerdatabase draait de suite met `-n auto` met nul werkers en dezelfde
#   herstelmelding, en blijven alle werkerdatabases ongewijzigd; met vier kloppende
#   werkerdatabases draaien vier werkers (de afwijkende databasenaam dekt
#   backend/tests/test_testdatabases.py);
# - scripts/test-databases.sh op een bestaand volume zonder aimm_test_gw2, met een
#   bewust gesloten aimm_test_gw1 (ALLOW_CONNECTIONS false) en waar aimm_app geen CONNECT
#   op aimm_test heeft maar wel TEMPORARY van de eigenaar én TEMPORARY WITH GRANT OPTION
#   van een tweede bevoegde rol (R4-F1), met een vreemde bereikbare database
#   aimm_test_gw2_onvoltooid (eigenaar aimm, met proefrij) en een onbereikbare werknaam
#   van een onderbroken aanroep: de eerste aanroep maakt onder een eigen werknaam
#   aimm_test_gw2, met eigenaar aimm_test en dezelfde effectieve rechten (TEMPORARY WITH
#   GRANT OPTION voor aimm_app), zonder rechten voor PUBLIC en CONNECT voor aimm_app; beide andere databases blijven gelijk (naam, eigenaar,
#   rechten, verbindingsstatus, proefrij); gw1 blijft gesloten met dezelfde ACL; rollen,
#   lidmaatschappen en proefrijen blijven gelijk; herhalen wijzigt niets;
# - script en suite weigeren een nagebootst aimm-dev vóór databasecontact; beide
#   README-commando's stoppen al bij het laden, vóór Compose de Engine of de db-dienst
#   benadert, ook met AIMM_TEST_NOOIT_GEZET gezet (de grens hangt van geen variabele af);
# - geen synthetisch wachtwoord in de uitvoer of dit log, ook niet bij verbindingsfouten.
# Stopt bij de eerste afwijking (exit 1); log: artifacts/verify-test-databases-<UTC>.log.
#
# Gebruik vanuit de repository-root: sh scripts/verify-test-databases.sh
set -u

[ $# -eq 0 ] || {
    echo "Gebruik: sh scripts/verify-test-databases.sh" >&2
    exit 2
}

verify_name=verify-test-databases
# shellcheck source=scripts/verify-lib.sh
. "$(dirname "$0")/verify-lib.sh"

workers="aimm_test_gw0 aimm_test_gw1 aimm_test_gw2 aimm_test_gw3"

# SQL als migratierol in database $1 van de db-container; uitvoer zonder opmaak.
db_in() { must dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1" -Atc "$2"' sh "$1" "$2"; }

value() { tr -d '\r' <"$out"; }

# De snapshotfuncties loggen hun SQL; alleen de waarde gaat naar stdout.
# Rollen en lidmaatschappen van aimm_app en aimm_test, als één regel.
roles() {
    db_in aimm "SELECT string_agg(format('%s:%s%s%s%s%s', rolname, rolsuper, rolcreatedb, rolcreaterole, rolinherit, rolcanlogin), ' ' ORDER BY rolname) || ' ' || coalesce((SELECT string_agg(format('%s>%s:%s%s%s', r.rolname, m.rolname, a.admin_option, a.inherit_option, a.set_option), ' ') FROM pg_auth_members a JOIN pg_roles r ON r.oid = a.roleid JOIN pg_roles m ON m.oid = a.member WHERE m.rolname LIKE 'aimm%'), '') FROM pg_roles WHERE rolname IN ('aimm_app', 'aimm_test')" >/dev/null
    value | tr '\n' ' '
}

# Testdatabases met oid, eigenaar, ACL, verbindingslimiet en verbindingsstatus; een
# nieuwe oid zou opnieuw aanmaken verraden.
databases() {
    db_in aimm "SELECT datname, oid, pg_get_userbyid(datdba), datacl::text, datconnlimit, datallowconn FROM pg_database WHERE datname LIKE 'aimm\\_test%' ORDER BY datname" >/dev/null
    value | tr '\n' ' '
}

# Inhoud van de werkerdatabases $@ (een ontbrekende telt niet): tabellen buiten de
# systeemschema's en de proefrijen. Elke genoemde bestaande database heeft public.proef.
contents() {
    for database in "$@"; do
        db_in aimm "SELECT count(*) FROM pg_database WHERE datname = '$database'" >/dev/null
        [ "$(value)" = 1 ] || continue
        db_in "$database" "SELECT current_database() || '|' || coalesce((SELECT string_agg(schemaname || '.' || tablename, ',' ORDER BY 1) FROM pg_tables WHERE schemaname NOT IN ('pg_catalog', 'information_schema')), '') || '|' || coalesce((SELECT string_agg(waarde, ',' ORDER BY waarde) FROM public.proef), '')" >/dev/null
        value
    done | tr '\n' ' '
}

# Database $2 staat in snapshot $1 met eigenaar aimm_test, de ACL van aimm_test, geen
# limiet en bereikbaar.
like_aimm_test() {
    printf '%s\n' $1 | grep -qE "^$2\|[0-9]+\|aimm_test\|\{aimm_test=CTc/aimm_test\}\|-1\|t\$"
}

# Eigenaar, ACL, limiet en verbindingsstatus van database $2 in snapshot $1 (zonder oid).
acl_of() { printf '%s\n' $1 | grep "^$2|" | cut -d'|' -f3-; }

proefrij() {
    db_in "$1" "CREATE TABLE IF NOT EXISTS public.proef (waarde text); INSERT INTO public.proef VALUES ('proefrij-$1')"
}

# Eén korte integratietest met `-n auto`: de suite kiest het aantal werkers zelf.
suite() {
    run dc run --rm -T test pytest -m integration -n auto -p no:cacheprovider tests/test_seed_integration.py ||
        fail "suite faalde (exit $rc)"
}

message=
fallback() {
    before=$(contents $workers)
    suite
    expect "Integratietests serieel met 0 werkers"
    expect "sh scripts/test-databases.sh"
    expect_not "workers"
    line=$(grep -F "Integratietests serieel met 0 werkers" "$out")
    [ -z "$message" ] || [ "$line" = "$message" ] || fail "andere herstelmelding bij $1"
    message=$line
    [ "$(contents $workers)" = "$before" ] || fail "werkerdatabases gewijzigd bij $1"
    say "Terugval bij $1: nul werkers, dezelfde melding, werkerdatabases ongewijzigd"
}

source_commit start

begin "Wegwerpproject en images"
create_project
password=$(env_value AIMM_DB_TEST_PASSWORD)
[ -n "$password" ] || fail "geen synthetisch testwachtwoord in het env-bestand"
must dc --profile tools build db test
must dc up -d --wait --wait-timeout 120 db

begin "Nieuw volume: vier werkerdatabases; daarna een ouder volume nagebootst zonder aimm_test_gw2"
databases_new=$(databases)
for database in aimm_test $workers; do
    like_aimm_test "$databases_new" "$database" || fail "$database ontbreekt of wijkt af op een nieuw volume"
done
roles_before=$(roles)
case $roles_before in *"aimm_app>aimm_test:fft"*) ;; *) fail "rolvoorwaarden: lidmaatschap van aimm_test in aimm_app ontbreekt of wijkt af" ;; esac
for role in aimm_app aimm_test; do
    case $roles_before in *"$role:fff"*) ;; *) fail "rolvoorwaarden: $role heeft beheerrechten" ;; esac
done
db_in aimm "DROP DATABASE aimm_test_gw2"
say "Ontbrekende werkerdatabase: aimm_test_gw2"
for database in aimm_test aimm_test_gw0 aimm_test_gw1 aimm_test_gw3; do
    proefrij "$database"
done

begin "Terugval: één werkerdatabase ontbreekt"
fallback "ontbrekende aimm_test_gw2"

begin "Geldige extra toekenningen op aimm_test: aimm_app krijgt TEMPORARY van de eigenaar en TEMPORARY WITH GRANT OPTION van een tweede rol, geen CONNECT"
db_in aimm "GRANT TEMPORARY ON DATABASE aimm_test TO aimm_app"
# R4-F1: een tweede bevoegde rol geeft dezelfde TEMPORARY door, met grant option.
db_in aimm "CREATE ROLE aimm_proef_beheer NOLOGIN; GRANT TEMPORARY ON DATABASE aimm_test TO aimm_proef_beheer WITH GRANT OPTION; SET ROLE aimm_proef_beheer; GRANT TEMPORARY ON DATABASE aimm_test TO aimm_app WITH GRANT OPTION; RESET ROLE"
db_in aimm "SELECT datacl::text FROM pg_database WHERE datname = 'aimm_test'" >/dev/null
case $(value) in
    *aimm_app=T/aimm_test*aimm_app=T\*/aimm_proef_beheer*) ;;
    *) fail "aimm_test mist de twee TEMPORARY-toekenningen aan aimm_app: $(value)" ;;
esac
say "ACL van aimm_test: $(value)"

begin "Bewust gesloten werkerdatabase: aimm_test_gw1 krijgt ALLOW_CONNECTIONS false"
contents_gw1=$(contents aimm_test_gw1)
db_in aimm "ALTER DATABASE aimm_test_gw1 WITH ALLOW_CONNECTIONS false"
databases_before=$(databases)
case $(acl_of "$databases_before" aimm_test_gw1) in
    'aimm_test|{aimm_test=CTc/aimm_test}|-1|f') ;;
    *) fail "aimm_test_gw1 is niet gesloten met de oorspronkelijke ACL" ;;
esac

begin "Bestaande databases met een werknaam: een vreemde aimm_test_gw2_onvoltooid en een onderbroken aanroep"
# R3-F1: een database met een werknaam die deze aanroep niet zelf aanmaakte, hier van
# eigenaar aimm, bereikbaar en met een proefrij, mag nooit aimm_test_gw2 worden.
db_in aimm "CREATE DATABASE aimm_test_gw2_onvoltooid OWNER aimm"
proefrij aimm_test_gw2_onvoltooid
# Wat een onderbroken aanroep achterlaat: een onbereikbare werknaam van eigenaar aimm_test.
interrupted=aimm_test_gw2_w0123456789abcdef
db_in aimm "CREATE DATABASE $interrupted OWNER aimm_test ALLOW_CONNECTIONS false"
run dc exec -T db psql -X -U aimm_app -d "$interrupted" -c "SELECT 1" &&
    fail "aimm_app kan verbinden met de onderbroken $interrupted"
expect "is not currently accepting connections"
databases_before=$(databases)
foreign_before=$(printf '%s\n' $databases_before | grep '^aimm_test_gw2_onvoltooid|')
case $foreign_before in 'aimm_test_gw2_onvoltooid|'*'|aimm|'*'|-1|t') ;; *) fail "aimm_test_gw2_onvoltooid niet van eigenaar aimm of niet bereikbaar: $foreign_before" ;; esac
printf '%s\n' $databases_before | grep -q '^aimm_test_gw2|' && fail "aimm_test_gw2 bestaat al"
say "Vóór de aanroep: aimm_test_gw2 ontbreekt; $foreign_before; onderbroken $interrupted onbereikbaar"

begin "Provisioningsscript: maakt alleen aimm_test_gw2, de andere databases blijven gelijk"
# aimm_test_gw1 is gesloten: haar inhoud volgt na heropenen.
existing="aimm_test aimm_test_gw0 aimm_test_gw3 aimm_test_gw2_onvoltooid"
contents_before=$(contents $existing)
case $contents_before in *"aimm_test_gw2_onvoltooid|public.proef|proefrij-aimm_test_gw2_onvoltooid"*) ;; *) fail "geen proefrij in aimm_test_gw2_onvoltooid" ;; esac
must sh scripts/test-databases.sh --env-file "$env_file"
databases_first=$(databases)
expected_names=$( (printf '%s\n' $databases_before | cut -d'|' -f1; echo aimm_test_gw2) | sort | tr '\n' ' ')
[ "$(printf '%s\n' $databases_first | cut -d'|' -f1 | sort | tr '\n' ' ')" = "$expected_names" ] ||
    fail "andere testdatabases dan vooraf plus aimm_test_gw2 (een werknaam bleef staan): $databases_first"
case $(acl_of "$databases_first" aimm_test_gw2) in
    'aimm_test|'*'|-1|t') ;;
    *) fail "aimm_test_gw2 heeft niet eigenaar aimm_test of is niet bereikbaar: $(acl_of "$databases_first" aimm_test_gw2)" ;;
esac
# Effectieve rechten: per ontvanger en privilege, met grant option als één toekenning die geeft.
db_in aimm "SELECT d.datname || '=' || string_agg(format('%s:%s:%s', e.grantee, e.privilege_type, e.grantable), ',' ORDER BY e.grantee, e.privilege_type) FROM pg_database d, LATERAL (SELECT CASE a.grantee WHEN 0 THEN 'PUBLIC' ELSE a.grantee::regrole::text END AS grantee, a.privilege_type, bool_or(a.is_grantable) AS grantable FROM aclexplode(coalesce(d.datacl, acldefault('d', d.datdba))) a GROUP BY 1, 2) e WHERE d.datname IN ('aimm_test', 'aimm_test_gw2') GROUP BY d.datname ORDER BY d.datname" >/dev/null
effective=$(value | tr '\n' ' ')
[ "$effective" = "aimm_test=aimm_app:TEMPORARY:t,aimm_proef_beheer:TEMPORARY:t,aimm_test:CONNECT:f,aimm_test:CREATE:f,aimm_test:TEMPORARY:f aimm_test_gw2=aimm_app:TEMPORARY:t,aimm_proef_beheer:TEMPORARY:t,aimm_test:CONNECT:f,aimm_test:CREATE:f,aimm_test:TEMPORARY:f " ] ||
    fail "effectieve rechten van aimm_test_gw2 wijken af van aimm_test: $effective"
say "Effectieve rechten gelijk: $effective"
db_in aimm "SELECT string_agg(has_database_privilege(r, 'aimm_test_gw2', p)::text, ' ' ORDER BY n) FROM (VALUES (1, 'aimm_app', 'CONNECT'), (2, 'aimm_app', 'TEMPORARY WITH GRANT OPTION'), (3, 'aimm_proef_beheer', 'TEMPORARY WITH GRANT OPTION'), (4, 'public', 'CONNECT'), (5, 'public', 'TEMPORARY'), (6, 'public', 'CREATE')) v(n, r, p)" >/dev/null
[ "$(value)" = "false true true false false false" ] ||
    fail "aimm_test_gw2: CONNECT aimm_app, TEMPORARY* aimm_app en aimm_proef_beheer, PUBLIC CONNECT/TEMPORARY/CREATE = $(value)"
db_in aimm_test_gw2 "SELECT count(*) FROM pg_tables WHERE schemaname NOT IN ('pg_catalog', 'information_schema')" >/dev/null
[ "$(value)" = 0 ] || fail "aimm_test_gw2 is niet leeg: geen nieuwe database"
say "aimm_test_gw2 nieuw en leeg: $(acl_of "$databases_first" aimm_test_gw2); TEMPORARY WITH GRANT OPTION zonder CONNECT voor aimm_app; PUBLIC zonder rechten"
for database in $existing aimm_test_gw1 $interrupted; do
    old=$(printf '%s\n' $databases_before | grep "^$database|")
    new=$(printf '%s\n' $databases_first | grep "^$database|")
    [ "$old" = "$new" ] || fail "$database is gewijzigd door het script ($old -> $new)"
done
say "Ongewijzigd (naam, oid, eigenaar, rechten, limiet, verbindingsstatus): $(printf '%s\n' $databases_first | grep -E '^aimm_test_gw2_(onvoltooid|w)' | tr '\n' ' ')"
[ "$(roles)" = "$roles_before" ] || fail "rollen of lidmaatschappen gewijzigd door het script"
[ "$(contents $existing)" = "$contents_before" ] || fail "proefrijen of tabellen gewijzigd door het script"
case $contents_before in "aimm_test|"*"|proefrij-aimm_test "*) ;; *) fail "geen proefrij in aimm_test" ;; esac
say "Proefrijen ongewijzigd: $contents_before"

begin "Provisioningsscript opnieuw: toestand gelijk"
must sh scripts/test-databases.sh --env-file "$env_file"
[ "$(databases)" = "$databases_first" ] || fail "herhaling wijzigde de testdatabases"
[ "$(roles)" = "$roles_before" ] || fail "herhaling wijzigde rollen of lidmaatschappen"
[ "$(contents $existing)" = "$contents_before" ] || fail "herhaling wijzigde de inhoud"
say "Herhaling: testdatabases, rollen en inhoud gelijk; aimm_test_gw1 nog gesloten"

begin "aimm_test_gw1 weer openen: inhoud ongewijzigd"
db_in aimm "ALTER DATABASE aimm_test_gw1 WITH ALLOW_CONNECTIONS true"
[ "$(contents aimm_test_gw1)" = "$contents_gw1" ] || fail "inhoud van aimm_test_gw1 gewijzigd"
case $contents_gw1 in "aimm_test_gw1|"*"proefrij-aimm_test_gw1 ") ;; *) fail "geen proefrij in aimm_test_gw1" ;; esac

begin "Vier kloppende werkerdatabases: vier werkers"
proefrij aimm_test_gw2
suite
expect "Integratietests met 4 werkers"
expect "created: 4/4 workers"
expect_not "Integratietests serieel"

begin "Terugval: één werkerdatabase onbereikbaar (verbindingslimiet 0)"
db_in aimm "ALTER DATABASE aimm_test_gw1 CONNECTION LIMIT 0"
fallback "onbereikbare aimm_test_gw1"
db_in aimm "ALTER DATABASE aimm_test_gw1 CONNECTION LIMIT -1"

begin "Terugval: één werkerverbinding met een andere gebruiker (aimm_app)"
db_in aimm "ALTER ROLE aimm_test IN DATABASE aimm_test_gw3 SET role = 'aimm_app'"
fallback "andere gebruiker op aimm_test_gw3"
db_in aimm "ALTER ROLE aimm_test IN DATABASE aimm_test_gw3 RESET role"

begin "Nagebootst aimm-dev: het script weigert zonder enige docker-aanroep"
fake_dir="$root/artifacts/.verify-test-databases-$started"
scratch=$fake_dir
mkdir -p "$fake_dir/bin" || fail "kan $fake_dir niet aanmaken"
printf '#!/bin/sh\nprintf "%%s\\n" "$*" >>"%s/calls"\nexit 1\n' "$fake_dir" >"$fake_dir/bin/docker"
chmod +x "$fake_dir/bin/docker" || fail "kan de nagebootste docker niet uitvoerbaar maken"
sed 's/^COMPOSE_PROJECT_NAME=.*/COMPOSE_PROJECT_NAME=aimm-dev/' "$env_file" >"$fake_dir/aimm-dev.env" ||
    fail "kan het nagebootste env-bestand niet maken"
run env PATH="$fake_dir/bin:$PATH" sh scripts/test-databases.sh --env-file "$fake_dir/aimm-dev.env" &&
    fail "het script accepteerde project aimm-dev"
expect "Geweigerd"
[ ! -e "$fake_dir/calls" ] || fail "het script riep docker aan voor aimm-dev: $(cat "$fake_dir/calls")"

begin "Nagebootst aimm-dev: de suite weigert vóór databasecontact (database gestopt)"
must dc stop db
# Een echt project aimm-dev raakt deze proef niet: DOCKER_HOST wijst naar een socket
# zonder Engine. Zonder weigering zou Compose die eerst aanroepen (tegenproef hieronder).
no_engine=unix:///nonexistent/aimm-geen-engine.sock
# AIMM_TEST_NOOIT_GEZET gezet (R2-F1): de grens hangt van geen variabele af.
for args in "" "pytest -m integration -n 0 -p no:cacheprovider"; do
    # shellcheck disable=SC2086 # de README-argumenten bewust gesplitst
    run env DOCKER_HOST="$no_engine" AIMM_TEST_NOOIT_GEZET=1 AIMM_TEST_GEWEIGERD=1 docker compose -f "$root/compose.yaml" --project-directory "$root" \
        --env-file "$fake_dir/aimm-dev.env" run --build --rm test $args &&
        fail "Compose accepteerde project aimm-dev (run --build --rm test $args)"
    expect "Geweigerd: integratietests alleen in een testomgeving, niet voor project aimm-dev"
    expect_not "docker API"
done
run env DOCKER_HOST="$no_engine" docker compose -f "$root/compose.yaml" --project-directory "$root" \
    --env-file "$env_file" run --build --rm test && fail "tegenproef: Compose draaide zonder Engine"
expect "docker API"
expect_not "Geweigerd"
say "README-commando's: aimm-dev geweigerd bij het laden, zonder Engine-contact; het eigen project zoekt de Engine wel"
for mode in auto 0; do
    run dc run --rm -T --no-deps -e AIMM_COMPOSE_PROJECT=aimm-dev test \
        pytest -m integration -n "$mode" -p no:cacheprovider tests/test_seed_integration.py &&
        fail "de suite accepteerde project aimm-dev (-n $mode)"
    expect "Geweigerd: integratietests alleen in een testomgeving"
    expect_not "OperationalError"
    expect_not "passed"
done

begin "Geen synthetisch wachtwoord in uitvoer of log"
if grep -qF -- "$password" "$log"; then
    fail_without_logs "het synthetische testwachtwoord staat in dit log"
fi
say "Het synthetische testwachtwoord staat niet in dit log"

source_commit end
say "ALLE CONTROLES GESLAAGD"
