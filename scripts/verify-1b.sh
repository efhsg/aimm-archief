#!/bin/sh
# Laag-2-verificatie van fase 1 (stap 1a en 1b) in één doorloop: bouwen, migreren,
# rollen, seeden, starten en controleren; stopt bij de eerste afwijking (exit 1).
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
# De doorloop draait in een eigen wegwerpproject `aimm-verify-<utc>-<hex>` met een eigen
# env-bestand (artifacts/.verify-1b-<UTC>.env), eigen geheimen en het eerste vrije
# poortpaar vanaf 8600 (web) / 18600 (db). De .env, containers en het volume van de
# werkinstantie (aimm-dev of een worktree) worden niet gelezen of aangeraakt. Na
# afloop, ook bij een afwijking of afbreken, verwijdert het script containers (ook de
# claims), netwerk, volumes en images van het wegwerpproject en het env-bestand. De
# gedeelde tooling-images blijven. Die wegwerpprojectlogica staat in scripts/verify-lib.sh.
set -u

case ${1:-} in
    "") build_mode=cached ;;
    --no-cache) build_mode=clean ;;
    *)
        echo "Gebruik: sh scripts/verify-1b.sh [--no-cache]" >&2
        exit 2
        ;;
esac
# De lockfilecontrole draait ook met buildcache altijd opnieuw (--no-cache-filter).
if [ "$build_mode" = clean ]; then
    no_cache=--no-cache
    lock_cache=--no-cache
else
    no_cache=
    lock_cache="--no-cache-filter lockcheck"
fi

verify_name=verify-1b
# shellcheck source=scripts/verify-lib.sh
. "$(dirname "$0")/verify-lib.sh"

backend_tooling=aimm-backend-tooling:py3.15.2-uv0.13.6
frontend_tooling=aimm-frontend-tooling:node26.13.0-pnpm12.16.1

port_bindings() {
    docker inspect -f '{{range $p, $b := .HostConfig.PortBindings}}{{range $b}}{{.HostIp}}:{{.HostPort}}->{{$p}} {{end}}{{end}}' "$(container "$1")"
}

# HTTP-verzoek vanuit de web-container, via de servicenaam in het stacknetwerk; alleen
# voor de HTML-schil en de interne health-routes (geen credentials in web).
# Uitvoer: de body (modus ok/any) en altijd een regel "HTTP <status>".
# Modus ok faalt bij status >= 400; any en status falen alleen bij geen antwoord.
fetch_js='const [url, mode] = process.argv.slice(1); fetch(url, { signal: AbortSignal.timeout(20000) }).then(async (r) => { const body = await r.text(); if (mode !== "status") console.log(body); console.log(`HTTP ${r.status}`); if (mode === "ok" && !r.ok) process.exit(1); }, (e) => { console.log(`fout ${e.message}`); process.exit(1); });'

http_get() { must dc exec -T web node -e "$fetch_js" "$1" "${2:-ok}"; }

ready_probe() {
    http_get http://api:8000/health/ready any
}

# API-verzoek als client in het stacknetwerk: een wegwerpcontainer met de
# frontend-tooling-image (Node) en scripts/http-check.mjs via stdin. Sleutel en
# cookie gaan alleen via de omgeving mee (-e zonder waarde) en komen niet in het log.
api_call() {
    say "\$ api $*"
    { docker run --rm -i --network "${project}_default" --cap-drop ALL \
        --security-opt no-new-privileges -e AIMM_KEY -e AIMM_COOKIE \
        "$frontend_tooling" node --input-type=module - "$@" \
        <"$root/scripts/http-check.mjs" 2>&1; echo $? >"$rc_file"; } | tee "$out" | stamp
    rc=$(cat "$rc_file")
    say "  exit $rc"
    [ "$rc" -eq 0 ] || fail "geen HTTP-antwoord voor: $*"
}

# Ontgrendelen als de browser (Origin van web) en de sessiecookie bewaren in
# AIMM_COOKIE; het log toont de cookie-attributen, niet de waarde.
unlock_session() {
    say "\$ api $web/api/v1/auth/unlock --method POST --origin $origin --key-body --token-out"
    docker run --rm -i --network "${project}_default" --cap-drop ALL \
        --security-opt no-new-privileges -e AIMM_KEY \
        "$frontend_tooling" node --input-type=module - \
        "$web/api/v1/auth/unlock" --method POST --origin "$origin" --key-body --token-out \
        <"$root/scripts/http-check.mjs" >"$out" 2>&1 || fail "geen HTTP-antwoord bij ontgrendelen"
    AIMM_COOKIE=$(sed -n 's/^TOKEN //p' "$out")
    export AIMM_COOKIE
    sed -i '/^TOKEN /d' "$out"
    stamp <"$out"
    expect "HTTP 204"
    [ -n "$AIMM_COOKIE" ] || fail "geen sessiecookie na ontgrendelen"
}

# Browsercontrole in Chromium (e2e-image, stacknetwerk): verschijnt de tekst in <main>?
# Screenshot naar artifacts/verify-1b-<UTC>-<label>.png. --no-deps: een bewust gestopte
# api blijft gestopt.
browser_state() {
    label=$1
    shift
    shot="$root/artifacts/verify-1b-$started-$label.png"
    say "\$ dc run --rm -T --no-deps e2e node --input-type=module - $* < scripts/browser-state.mjs"
    dc run --rm -T --no-deps e2e node --input-type=module - "$@" \
        <"$root/scripts/browser-state.mjs" >"$out" 2>&1
    rc=$?
    sed -n 's/^PNG //p' "$out" | base64 -d >"$shot" 2>/dev/null
    sed -i '/^PNG /d' "$out"
    stamp <"$out"
    say "  exit $rc; screenshot $shot"
    [ "$rc" -eq 0 ] || fail "browser toont niet: $1"
}

lockfiles_hash() { git hash-object backend/uv.lock frontend/pnpm-lock.yaml | tr '\n' ' '; }

say "AIMM verificatie fase 1 (1a en 1b), bouwmodus $build_mode; log: $log"

source_commit start

begin "Omgeving vastleggen"
command -v docker >/dev/null 2>&1 || fail "docker ontbreekt"
must docker version --format 'Docker Engine {{.Server.Version}}'
must docker compose version
say "UID $(id -u), DOCKER_HOST=${DOCKER_HOST:-standaard}"
locks_before=$(lockfiles_hash)
say "Lockfiles (git hash-object uv.lock, pnpm-lock.yaml): $locks_before"

begin "Wegwerpproject: eigen env-bestand, projectnaam, web- en databasepoort"
create_project
must dc config --images
expect "$project-backend"
expect "$project-web"

begin "Tooling-image backend bouwen"
must docker build $no_cache --target tooling -t "$backend_tooling" -f docker/backend.Dockerfile .

begin "Toolversies backend"
must docker run --rm "$backend_tooling" sh -c 'python --version && uv --version'
expect "Python 3.15.2"
expect "uv 0.13.6"

begin "uv.lock is actueel (build-stap lockcheck, zonder mounts)"
must docker build $lock_cache --progress=plain --output type=cacheonly --target lockcheck -f docker/backend.Dockerfile .
expect "RUN uv lock --check"
expect "Resolved"

begin "Tooling-image frontend bouwen"
must docker build $no_cache --target tooling -t "$frontend_tooling" -f docker/frontend.Dockerfile .

begin "Toolversies frontend"
must docker run --rm "$frontend_tooling" sh -c 'node --version && pnpm --version'
expect "v26.13.0"
expect "12.16.1"

begin "pnpm-lock.yaml is actueel (build-stap lockcheck, zonder mounts)"
must docker build $lock_cache --progress=plain --output type=cacheonly --target lockcheck -f docker/frontend.Dockerfile .
expect "RUN pnpm install --lockfile-only --frozen-lockfile"
expect "Done in"

begin "App-images bouwen (er draait geen database of API)"
must dc ps --all --quiet
[ ! -s "$out" ] || fail "er draaien nog containers tijdens de build"
# Met profiel tools: ook de testimage (integratietests); migrate gebruikt de backendimage.
must dc --profile tools build $no_cache
must docker image inspect --format '{{.RepoTags}}' "$project-db" "$project-backend" "$project-web" "$project-backend-test" "$project-e2e"

begin "Database starten"
must dc up -d --wait --wait-timeout 120 db
wait_healthy db 10

begin "Migreren op een lege database"
must dc run --rm -T migrate
expect "Running upgrade  -> 0001"
expect "Running upgrade 0001 -> 0002"

begin "Tweede migratie wijzigt niets"
must dc run --rm -T migrate
expect_not "Running upgrade"
must dc run --rm -T migrate alembic current
expect "(head)"

begin "Rollen: applicatierol zonder superuser- of migratierechten, testdatabase apart"
# Wachtwoorden blijven in de db-container (omgeving); het log toont alleen namen.
must dc exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "SELECT rolname, rolsuper, rolcreatedb, rolcreaterole FROM pg_roles WHERE rolname IN (current_user, '"'aimm_app', 'aimm_test'"') ORDER BY rolname"'
expect "aimm|t|t|t"
expect "aimm_app|f|f|f"
expect "aimm_test|f|f|f"
must dc exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "SELECT tableowner FROM pg_tables WHERE schemaname = '"'securities'"' GROUP BY tableowner"'
[ "$(tr -d '\r' <"$out")" = "$(env_value POSTGRES_USER)" ] || fail "tabellen in securities zijn niet van de migratierol"
run dc exec -T db sh -c 'PGPASSWORD="$AIMM_DB_APP_PASSWORD" psql -h 127.0.0.1 -U aimm_app -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -c "CREATE TABLE securities.verboden (id int)"' &&
    fail "aimm_app mag een tabel aanmaken"
expect "permission denied for schema securities"
run dc exec -T db sh -c 'PGPASSWORD="$AIMM_DB_APP_PASSWORD" psql -h 127.0.0.1 -U aimm_app -d aimm_test -c "SELECT 1"' &&
    fail "aimm_app kan verbinden met de testdatabase"
expect "permission denied for database"
run dc exec -T db sh -c 'PGPASSWORD="$AIMM_DB_TEST_PASSWORD" psql -h 127.0.0.1 -U aimm_test -d "$POSTGRES_DB" -c "SELECT 1"' &&
    fail "aimm_test kan verbinden met de applicatiedatabase"
expect "permission denied for database"

begin "Integratietest: mislukte notering laat geen gedeeltelijke seed achter (testdatabase)"
must dc run --rm -T test pytest tests/test_seed_integration.py -m integration -p no:cacheprovider -W error -v
expect "test_failed_listing_leaves_no_partial_seed_identity PASSED"
expect "1 passed"

begin "web en api starten (lege database)"
must dc up -d --wait --wait-timeout 180 web api
wait_healthy api 10
wait_healthy web 10

begin "Status, poorten, gebruikers en gebouwde start zonder bronmounts"
must dc ps
# Alleen web en db publiceren, elk precies één poort en uitsluitend op 127.0.0.1;
# elke andere draaiende dienst heeft geen hostpoort.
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
for check in api:1000 web:1000 db:999; do
    service=${check%%:*}
    must dc exec -T "$service" id -u
    [ "$(tr -d '\r\n' <"$out")" = "${check#*:}" ] || fail "$service draait niet als UID ${check#*:}"
done
must docker inspect -f '{{len .Mounts}} mounts: {{range .Mounts}}{{.Type}}:{{.Source}} {{end}}' "$(container web)"
expect "0 mounts"
# api: alleen het eigen, schrijfbare documentvolume (F2.4).
must docker inspect -f '{{len .Mounts}} mounts: {{range .Mounts}}{{.Type}}:{{.Name}}:{{.Destination}}:rw={{.RW}} {{end}}' "$(container api)"
expect "1 mounts: volume:${project}_documents:/data/documents:rw=true "
# db: alleen het eigen volume; docker/db-init.sh zit in de image (geen bind-mount).
must docker inspect -f '{{len .Mounts}} mounts: {{range .Mounts}}{{.Type}}:{{.Name}}:{{.Destination}} {{end}}' "$(container db)"
expect "1 mounts: volume:${project}_db-data:/var/lib/postgresql "
must dc exec -T web sh -c 'env | cut -d= -f1 | sort'
expect_not "AIMM_API_KEY"
expect_not "DATABASE_URL"

begin "Logs na de start"
must dc logs --no-color api web
expect "Application startup complete"
expect_not "Traceback"

begin "Toegang: zonder of met foute sleutel 401, vreemde origin muteert niet"
api_call "$web/api/v1/securities"
expect "HTTP 401"
expect "cache-control: no-store"
api_call "$web/api/v1/securities" --auth bearer-wrong
expect "HTTP 401"
api_call "$web/api/v1/auth/unlock" --method POST --origin "$origin" --json '{"key": "onjuiste-sleutel"}'
expect "HTTP 401"
expect_not "set-cookie"
api_call "$web/api/v1/auth/unlock" --method POST --origin http://evil.localhost:8504 --json '{"key": "onjuiste-sleutel"}'
expect "HTTP 403"
unlock_session
for attribute in "set-cookie: aimm_session=<verborgen>;" HttpOnly Max-Age=2592000 Path=/api/v1 SameSite=strict; do
    expect "$attribute"
done
expect_not "Domain="
expect_not "Secure"
api_call "$web/api/v1/securities" --auth cookie
expect "HTTP 200"
expect "cache-control: no-store"
expect_regex '^\[\]$'
api_call "$web/api/v1/auth/lock" --method POST --auth cookie --origin http://evil.localhost:8504
expect "HTTP 403"
api_call "$web/api/v1/auth/lock" --method POST --auth cookie
expect "HTTP 403"
api_call "$web/api/v1/securities" --auth bearer
expect "HTTP 200"
say "Lege database: de lijst is [] met cookie en met bearer"

begin "Browser: ontgrendelen en de lege status van de aandelenpagina"
browser_state leeg "Er zijn nog geen aandelen" --unlock

begin "Seeden, twee keer"
must dc run --rm -T api aimm seed
security_id=$(sed -n "s/^Seed gereed: AIMM-DEMO 'AIMM Demo-aandeel' (id \([0-9a-f-]*\))\$/\1/p" "$out")
[ -n "$security_id" ] || fail "geen seedregel met id gevonden"
must dc run --rm -T api aimm seed
expect "(id $security_id)"
say "Seed-id $security_id is na herhalen gelijk"

begin "Pagina en API via web (vanuit het stacknetwerk)"
http_get "$web/"
expect '<html lang="nl">'
expect "Aandelen laden"
api_call "$web/api/v1/securities" --auth cookie
expect "HTTP 200"
expect "\"id\":\"$security_id\""
expect '"name":"AIMM Demo-aandeel"'
expect '"symbol":"AIMM-DEMO"'
expect '"exchange":"DEMO"'
expect '"currency":"EUR"'
expect '"is_fictitious":true'
api_call "$web/api/v1/securities/$security_id" --auth bearer
expect "HTTP 200"
expect "\"id\":\"$security_id\""
expect "x-request-id: aanwezig"
http_get "$web/health/ready" status
expect "HTTP 404"
api_call "$web/api/v1/auth/lock" --method POST --auth cookie --origin "$origin"
expect "HTTP 204"
expect "set-cookie: aimm_session=;"
expect "Max-Age=0"
must dc logs --no-color api
expect_regex '\[[0-9a-f]{32}\] GET /api/v1/securities 200'
expect_regex '\[[0-9a-f]{32}\] POST /api/v1/auth/unlock 401'

begin "Databasecontract: hernoemen, ongeldige invoer en onbekende ID"
unlock_session
detail="$web/api/v1/securities/$security_id"
api_call "$detail" --method PATCH --auth cookie --origin "$origin" --json '{"name": "  Hernoemd via verify  "}'
expect "HTTP 200"
expect "\"id\":\"$security_id\""
expect '"name":"Hernoemd via verify"'
expect '"symbol":"AIMM-DEMO"'
long_name=$(printf '%0200d' 0)
api_call "$detail" --method PATCH --auth bearer --json "{\"name\": \"$long_name\"}"
expect "HTTP 200"
expect "\"name\":\"$long_name\""
api_call "$detail" --method PATCH --auth bearer --json '{"name": "Hernoemd via verify"}'
expect "HTTP 200"
for invalid in '{"name": ""}' '{"name": "   "}' "{\"name\": \"${long_name}1\"}" '{"name": 5}' \
    '{"name": null}' '{}' '{"name": "Nieuw", "symbol": "X"}' '[]' 'geen json'; do
    api_call "$detail" --method PATCH --auth cookie --origin "$origin" --json "$invalid"
    expect "HTTP 422"
done
api_call "$web/api/v1/securities/geen-uuid" --method PATCH --auth bearer --json '{"name": "Nieuw"}'
expect "HTTP 422"
api_call "$web/api/v1/securities/geen-uuid" --auth bearer
expect "HTTP 422"
api_call "$web/api/v1/securities/00000000-0000-4000-8000-000000000000" --method PATCH --auth bearer --json '{"name": "Nieuw"}'
expect "HTTP 404"
api_call "$web/api/v1/securities/00000000-0000-4000-8000-000000000000" --auth bearer
expect "HTTP 404"
api_call "$detail" --method PATCH --auth cookie --origin http://evil.localhost:8504 --json '{"name": "Van elders"}'
expect "HTTP 403"
api_call "$detail" --method PATCH --auth cookie --origin "$origin" --content-type text/plain --json '{"name": "Als tekst"}'
expect "HTTP 415"
api_call "$detail" --auth bearer
expect '"name":"Hernoemd via verify"'
say "Ongeldige wijzigingen schreven niets: de naam is nog 'Hernoemd via verify'"

begin "Playwright-smoketest: ontgrendelen, hernoemen (fout en herstel), opnieuw lezen"
new_name="AIMM Demo-aandeel (hernoemd in de browser)"
E2E_NEW_NAME=$new_name
export E2E_NEW_NAME
must dc run --rm -T --no-deps -e E2E_NEW_NAME e2e
expect "1 passed"
expect "HERNOEMD: $new_name"

begin "Opleverdoorloop: onafhankelijk lezen, opnieuw seeden, containers vervangen"
api_call "$detail" --auth bearer
expect "\"name\":\"$new_name\""
must dc run --rm -T api aimm seed
expect "Seed gereed: AIMM-DEMO '$new_name' (id $security_id)"
must dc up -d --force-recreate --wait --wait-timeout 180 api web
must dc ps --format '{{.Service}} {{.CreatedAt}} {{.Status}}'
api_call "$web/api/v1/securities" --auth bearer --array-length
expect "\"id\":\"$security_id\""
expect "\"name\":\"$new_name\""
expect "array-length: 1"
browser_state doorloop "$new_name" --unlock
say "Na seed en vervangen containers: hetzelfde id, de nieuwe naam, één effect"

begin "Rotatie: nieuwe sleutel en herstart van api trekken oude sleutel en cookie in"
unlock_session
api_call "$web/api/v1/securities" --auth cookie
expect "HTTP 200"
rotated=$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')
say "\$ AIMM_API_KEY=<nieuwe sleutel> dc up -d --wait api"
(
    AIMM_API_KEY=$rotated
    export AIMM_API_KEY
    dc up -d --wait --wait-timeout 120 api
) >"$out" 2>&1 || fail "api start niet met de nieuwe sleutel"
stamp <"$out"
api_call "$web/api/v1/securities" --auth cookie
expect "HTTP 401"
api_call "$web/api/v1/securities" --auth bearer
expect "HTTP 401"
original_key=$AIMM_KEY
AIMM_KEY=$rotated
api_call "$web/api/v1/securities" --auth bearer
AIMM_KEY=$original_key
expect "HTTP 200"
must dc up -d --wait --wait-timeout 120 api
api_call "$web/api/v1/securities" --auth bearer
expect "HTTP 200"
say "Oude cookie en sleutel 401 na rotatie, nieuwe sleutel 200; daarna weer de oorspronkelijke sleutel"

begin "API onbereikbaar: duidelijke melding in de browser, daarna herstel"
must dc stop api
api_call "$web/api/v1/securities" --auth bearer
expect "HTTP 500"
expect "x-request-id: afwezig"
browser_state onbereikbaar "De API is niet bereikbaar"
expect "Aandelen laden mislukt: De API is niet bereikbaar."
expect "Opnieuw proberen"
expect_not "HTTP 500"
must dc start api
wait_healthy api 60
browser_state herstel "$new_name" --unlock

begin "Persistentie na down en up"
must dc down
must docker volume inspect --format '{{.Name}}' "${project}_db-data"
must dc up -d --wait --wait-timeout 180 web api
api_call "$web/api/v1/securities" --auth bearer --array-length
expect "\"id\":\"$security_id\""
expect "\"name\":\"$new_name\""
expect "array-length: 1"

begin "Readiness met database"
ready_probe
expect '{"status":"ready"}'
expect "HTTP 200"

begin "Readiness zonder database"
must dc stop db
must dc ps --status running --services
expect "api"
expect "web"
expect_not "db"
probe_start=$(date +%s)
ready_probe
probe_seconds=$(($(date +%s) - probe_start))
expect '{"status":"not_ready"}'
expect "HTTP 503"
[ "$probe_seconds" -le 15 ] || fail "readiness duurde $probe_seconds s (begrensde wachttijd verwacht)"
say "Readiness negatief binnen $probe_seconds s"
api_call "$web/api/v1/securities" --auth bearer
expect "HTTP 503"
expect "Database tijdelijk niet beschikbaar"

begin "Database weer starten"
must dc start db
wait_healthy db 90
ready_probe
expect '{"status":"ready"}'
expect "HTTP 200"
api_call "$web/api/v1/securities" --auth bearer
expect "\"id\":\"$security_id\""

begin "Geen geheimen in logs"
dc logs --no-color >"$out" 2>&1
for name in AIMM_API_KEY POSTGRES_PASSWORD AIMM_DB_APP_PASSWORD AIMM_DB_TEST_PASSWORD; do
    value=$(env_value "$name")
    if grep -qF -- "$value" "$out" || grep -qF -- "$value" "$log"; then
        fail "de waarde van $name staat in de containerlogs of in dit log"
    fi
done
for value in "$AIMM_COOKIE" "$rotated"; do
    if [ -n "$value" ] && { grep -qF -- "$value" "$out" || grep -qF -- "$value" "$log"; }; then
        fail "een sessiecookie of de rotatiesleutel staat in de containerlogs of in dit log"
    fi
done
say "Sleutels, wachtwoorden en sessiecookie staan niet in de containerlogs of in dit log"

begin "Lockfiles ongewijzigd na installatie, builds en controles"
locks_after=$(lockfiles_hash)
say "Lockfiles nu: $locks_after"
[ "$locks_after" = "$locks_before" ] || fail "uv.lock of pnpm-lock.yaml is tijdens de doorloop gewijzigd"
run git status --short -- backend/uv.lock frontend/pnpm-lock.yaml frontend/src/generated

source_commit end
say "ALLE CONTROLES GESLAAGD"
