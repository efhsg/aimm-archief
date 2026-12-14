# Gedeelde wegwerpprojectlogica voor de laag-2-verificaties (scripts/verify-*.sh); wordt
# ingelezen met `. scripts/verify-lib.sh`, niet los uitgevoerd. Vooraf zet het script
# `verify_name` (bijvoorbeeld verify-1b); daarvan hangen log en env-bestand af:
# artifacts/<verify_name>-<UTC>.log en artifacts/.<verify_name>-<UTC>.env.
#
# Levert een eigen Compose-project `aimm-verify-<utc>-<hex>` met eigen env-bestand,
# eigen geheimen en het eerste vrije poortpaar vanaf 8600 (web) / 18600 (db)
# (`create_project`), plus `dc` voor elke Compose-aanroep daarop. Het env-bestand
# schrijft docker/setup-env.sh (met --env-file, --project en --port), zodat verify ook
# dat pad dekt. De .env, containers en volumes van de werkinstantie (aimm-dev of een
# worktree) worden niet gelezen of aangeraakt. Na afloop, ook bij een afwijking of
# afbreken, verwijdert `cleanup` met `remove_project` alle containers met het
# projectlabel (ook die van `dc run -d`) en de claims, daarna netwerken, volumes en
# images (ook oude, dangling images met het label van het project) van het
# wegwerpproject, het env-bestand en de hulpmappen in $scratch (alleen onder
# artifacts/.), en controleert dat er niets van over is (anders exitstatus 1).
# scripts/verify-cleanup.sh gebruikt `remove_project` voor verlaten projecten; een run
# houdt zolang hij leeft een lock (flock) op zijn log.
# Live-scripts laden de uitbreiding scripts/verify-live-lib.sh; die levert keep_project.
# `source_commit start` en `source_commit end` leggen de gecommitte bronversie vast en
# controleren die aan het eind; elk verify-script roept beide aan.
# Verder: tijdgestempeld loggen zonder meegekregen geheimen (say, stamp, run), stappen (begin), uitvoeren en controleren
# (run, must, expect, expect_regex, expect_not, expect_status, fail, fail_without_logs), melden
# (report_regex), env_value,
# container en wait_healthy.

# Geheimen die het script meekrijgt (de acceptatiehook geeft ze mee): say en stamp
# vervangen ze door *** voordat een regel het log of de terminal bereikt.
hidden_eodhd=${EODHD_API_KEY:-}
hidden_claude=${CLAUDE_CODE_OAUTH_TOKEN:-}
hidden_api=
hidden_contact=
herstart_acceptatie=

# Alleen het wegwerp-env-bestand bepaalt de Compose-variabelen: een geëxporteerde
# variabele zou daar voorrang op krijgen.
unset COMPOSE_PROJECT_NAME COMPOSE_FILE COMPOSE_PROFILES COMPOSE_ENV_FILES \
    AIMM_WEB_PORT AIMM_DB_PORT AIMM_HOSTNAME AIMM_API_URL AIMM_API_KEY AIMM_SESSION_DAYS \
    AIMM_LOCAL_TRUST AIMM_PRIVATE_ORIGIN AIMM_DB_APP_PASSWORD AIMM_DB_TEST_PASSWORD \
    POSTGRES_USER POSTGRES_PASSWORD POSTGRES_DB LOG_LEVEL AIMM_BACKUP_DIR EODHD_API_KEY EODHD_BASE_URL

: "${verify_name:?zet verify_name vóór het inlezen van verify-lib.sh}"
cd "$(dirname "$0")/.." || exit 1
root=$(pwd)

mkdir -p artifacts || exit 1
started=$(date -u +%Y%m%dT%H%M%SZ)
log="$root/artifacts/$verify_name-$started.log"
# Atomair aanmaken: een tweede run in dezelfde seconde en map stopt hier.
if ! (set -C && : >"$log") 2>/dev/null; then
    echo "Log $log bestaat al: er is in dezelfde seconde een andere verify-run gestart." >&2
    exit 1
fi
# Zolang de run leeft, houdt hij een lock op zijn log (fd 9; kindprocessen erven die).
# scripts/verify-cleanup.sh herkent daaraan een lopende run, ongeacht zijn leeftijd.
exec 9>>"$log"
flock -n 9 || { echo "Kan geen lock op $log nemen." >&2; exit 1; }
out="$root/artifacts/.$verify_name-$started.out"
rc_file="$root/artifacts/.$verify_name-$started.rc"
env_file="$root/artifacts/.$verify_name-$started.env"
# Tijd plus willekeurig achtervoegsel: ook twee runs in dezelfde seconde, uit
# verschillende worktrees, krijgen elk een eigen project.
project=aimm-verify-$(printf '%s' "$started" | tr '[:upper:]' '[:lower:]')-$(od -An -N3 -tx1 /dev/urandom | tr -d ' \n')
owned=
# Gezet door keep_project: het env-bestand blijft staan.
kept=
# Anonieme volumes van de claimcontainers (de postgres-image verklaart VOLUME).
claim_volumes=
# Gecommitte bronversie; source_commit start zet hem.
source_sha=
# Hulpmappen van een verify-script (bijvoorbeeld een wegwerpclone), gescheiden door
# spaties; cleanup verwijdert ze alleen als ze onder artifacts/. liggen.
scratch=
step=-1
failure=
failure_output=

ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }

# $1 zonder de meegekregen en de nu gezette geheimen.
hide() {
    hide_text=$1
    for hide_value in "$hidden_api" "$hidden_contact" "$hidden_eodhd" "$hidden_claude" "${EODHD_API_KEY:-}" "${CLAUDE_CODE_OAUTH_TOKEN:-}"; do
        [ -n "$hide_value" ] || continue
        hide_out=
        while :; do
            case $hide_text in
                *"$hide_value"*)
                    hide_out=$hide_out${hide_text%%"$hide_value"*}'***'
                    hide_text=${hide_text#*"$hide_value"}
                    ;;
                *) break ;;
            esac
        done
        hide_text=$hide_out$hide_text
    done
    printf '%s' "$hide_text"
}

# Regels van stdin zonder de geheimen; zonder geheimen ongewijzigd doorgegeven.
hide_lines() {
    if [ -z "$hidden_api$hidden_contact$hidden_eodhd$hidden_claude${EODHD_API_KEY:-}${CLAUDE_CODE_OAUTH_TOKEN:-}" ]; then
        cat
        return
    fi
    while IFS= read -r hide_line || [ -n "$hide_line" ]; do
        printf '%s\n' "$(hide "$hide_line")"
    done
}

say() { printf '%s %s\n' "$(ts)" "$(hide "$*")" | tee -a "$log"; }

stamp() {
    while IFS= read -r line || [ -n "$line" ]; do
        printf '%s   %s\n' "$(ts)" "$(hide "$line")"
    done | tee -a "$log"
}

fail() {
    # Bewaar de stapuitvoer vóór containerlogs en opruimen; cleanup meldt haar als laatste.
    failure_output=$(tail -n 10 "$out" 2>/dev/null) || failure_output=
    if [ -n "$owned" ]; then
        say "--- docker compose ps -a"
        dc ps -a 2>&1 | stamp
        say "--- docker compose logs"
        dc logs --no-color --timestamps 2>&1 | stamp
    fi
    fail_without_logs "$@"
}

# Als fail, maar zonder ps en containerlogs in het log: voor de sleutelcontrole, waar
# een containerlog de sleutel kan bevatten. Het opruimen loopt via de EXIT-trap.
fail_without_logs() {
    failure="AFWIJKING in stap $step: $*"
    say "$failure"
    say "VERIFICATIE MISLUKT; log: $log"
    exit 1
}

# Elke Compose-aanroep gaat expliciet naar het wegwerpproject en zijn env-bestand.
dc() { docker compose -p "$project" --env-file "$env_file" "$@"; }

# Resten van wegwerpproject $1, plus de volumes in $2 (de anonieme volumes van de claims).
leftovers() {
    {
        docker ps -aq --filter "label=com.docker.compose.project=$1"
        docker ps -aq --filter "label=nl.aimm.verify=$1"
        docker volume ls -q --filter "label=com.docker.compose.project=$1"
        docker network ls -q --filter "label=com.docker.compose.project=$1"
        docker images -q --filter "reference=$1-*"
        docker images -q --filter dangling=true --filter "label=com.docker.compose.project=$1"
        for volume in $2; do
            docker volume ls -q --filter "name=^$volume\$"
        done
    } 2>&1
}

# Verwijdert alles van wegwerpproject $1 op label en naam, zonder env-bestand of
# compose.yaml: eerst alle containers met het projectlabel (ook die van `dc run -d`,
# die `down` laat staan en die het netwerk vasthouden) en de claims, dan netwerken,
# volumes en images. $2: volumes die de aanroeper al kent. Controleert daarna dat er
# niets over is; anders meldt de functie de resten en geeft status 1.
remove_project() {
    rp_volumes="$2 $(docker ps -aq --filter "label=nl.aimm.verify=$1" |
        xargs -r docker inspect -f '{{range .Mounts}}{{.Name}} {{end}}' 2>/dev/null)"
    {
        docker ps -aq --filter "label=com.docker.compose.project=$1"
        docker ps -aq --filter "label=nl.aimm.verify=$1"
    } | sort -u | xargs -r docker rm -fv 2>&1 >/dev/null | stamp
    docker network ls -q --filter "label=com.docker.compose.project=$1" |
        xargs -r docker network rm 2>&1 >/dev/null | stamp
    docker volume ls -q --filter "label=com.docker.compose.project=$1" |
        xargs -r docker volume rm -f 2>&1 >/dev/null | stamp
    for image in $(docker images --format '{{.Repository}}' --filter "reference=$1-*"); do
        docker image rm "$image" 2>&1 | grep -vE '^(Deleted|Untagged):' | stamp
    done
    docker image prune -f --filter "label=com.docker.compose.project=$1" >/dev/null 2>&1
    for volume in $rp_volumes; do
        docker volume rm -f "$volume" >/dev/null 2>&1
    done
    rp_rest=$(leftovers "$1" "$rp_volumes")
    if [ -n "$rp_rest" ]; then
        say "OPRUIMEN ONVOLLEDIG; resten van $1:"
        printf '%s\n' "$rp_rest" | stamp
        return 1
    fi
    say "Geen containers, volumes, netwerken of images van $1 meer"
}

# Bij elke afloop: alleen wat dit script onder $project heeft aangemaakt verdwijnt.
cleanup() {
    status=$?
    trap - EXIT
    if [ -n "$herstart_acceptatie" ]; then
        herstel_acceptatie "$status" || status=1
    fi
    if [ -n "$owned" ]; then
        say "=== Opruimen: wegwerpproject $project"
        remove_project "$project" "$claim_volumes" || [ "$status" -ne 0 ] || status=1
    fi
    rm -f "$out" "$rc_file"
    [ -n "$kept" ] || rm -f "$env_file"
    for dir in $scratch; do
        case $dir in "$root"/artifacts/.*) rm -rf -- "$dir" ;; esac
    done
    if [ -n "$failure" ]; then
        say "$failure"
        [ -z "$failure_output" ] || printf '%s\n' "$failure_output" | stamp
    fi
    say "Log: $log"
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

# Gecommitte bronversie: `start` legt HEAD vast en weigert een vuile werkboom (ook
# ongevolgde bestanden); `end` controleert dat HEAD en werkboom niet zijn gewijzigd.
# Beide schrijven SHA en status in het log, zodat het log begint en eindigt met dezelfde
# bronversie.
source_commit() {
    case $1 in
        start) begin "Gecommitte bronversie vastleggen" ;;
        end) begin "Bronversie na de controles" ;;
        *) fail "source_commit: onbekende modus $1" ;;
    esac
    must git rev-parse HEAD
    sc_sha=$(cat "$out")
    must git status --porcelain=v1
    if [ "$1" = start ]; then
        [ ! -s "$out" ] || fail "commit eerst de werkboom; verify test de gecommitte HEAD"
        source_sha=$sc_sha
    else
        [ "$sc_sha" = "$source_sha" ] || fail "HEAD is tijdens de proef gewijzigd ($source_sha -> $sc_sha)"
        [ ! -s "$out" ] || fail "werkboom is tijdens de proef gewijzigd"
    fi
    say "Bronversie $sc_sha, werkboom schoon"
}

begin() {
    step=$((step + 1))
    say "=== Stap $step: $*"
}

# Voert een commando uit; uitvoer naar terminal en log, en naar $out voor controles. De
# geheimen verdwijnen vóór tee, zodat ook $out ze nooit bevat.
run() {
    say "\$ $*"
    { "$@" 2>&1; echo $? >"$rc_file"; } </dev/null | hide_lines | tee "$out" | stamp
    rc=$(cat "$rc_file")
    say "  exit $rc"
    return "$rc"
}

must() { run "$@" || fail "exitstatus $rc voor: $*"; }

expect() { grep -qF -- "$1" "$out" || fail "verwacht in uitvoer: $1"; }

expect_regex() { grep -qE -- "$1" "$out" || fail "verwacht in uitvoer (regex): $1"; }

# Een live-proef stopt alleen op uitkomsten die bij dezelfde invoer vastliggen. Een uitkomst die
# van een modelbeurt afhangt en die het product niet nodig heeft, is een melding: ontbreekt het
# patroon, dan logt report_regex `MELDING ontbreekt: <patroon>` en gaat de proef door (status 0,
# ook onder set -e).
report_regex() { grep -qE -- "$1" "$out" || say "MELDING ontbreekt: $1"; }

expect_not() { if grep -qF -- "$1" "$out"; then fail "onverwacht in uitvoer: $1"; fi; }

# HTTP-status uit de uitvoer van scripts/http-check.mjs (regel "HTTP <status>").
expect_status() { grep -qx "HTTP $1" "$out" || fail "verwacht HTTP $1"; }

env_value() { sed -n "s/^$1=//p" "$env_file" | tail -n 1; }

container() {
    id=$(dc ps -q "$1")
    [ -n "$id" ] || fail "geen container voor $1"
    printf '%s' "$id"
}

wait_healthy() {
    deadline=$(($(date +%s) + $2))
    while :; do
        health=$(docker inspect -f '{{.State.Health.Status}}' "$(container "$1")" 2>/dev/null)
        [ "$health" = healthy ] && break
        [ "$(date +%s)" -lt "$deadline" ] || fail "$1 werd niet healthy binnen $2 s (laatste status: $health)"
        sleep 2
    done
    say "$1 is healthy"
}

# Legt het anonieme volume van een claimcontainer vast voor de eindcontrole.
claim_volume() {
    volume=$(docker inspect -f '{{range .Mounts}}{{.Name}} {{end}}' "$1") || fail "kan volume van $1 niet vastleggen"
    claim_volumes="$claim_volumes $volume"
    say "Claimcontainer $1, volume: ${volume:-geen}"
}

# Projectnaam claimen en poortpaar reserveren; docker/setup-env.sh schrijft het
# env-bestand. Zet daarna db_image, port, db_port, host, origin, web, AIMM_KEY en
# AIMM_COOKIE (geëxporteerd).
create_project() {
    case $project in
        aimm-verify-[0-9]*-[0-9a-f]*) ;;
        *) fail "onverwachte projectnaam: $project" ;;
    esac
    work_project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' .env 2>/dev/null | tail -n 1)
    say "Werkinstantie (alleen de naam uit .env, als die bestaat): ${work_project:-geen}"
    [ "$project" != "$work_project" ] || fail "wegwerpproject heeft de naam van de werkinstantie"
    db_image=$(sed -n 's/^FROM[[:space:]]\{1,\}\(postgres:[^[:space:]]*\)[[:space:]]\{1,\}AS db[[:space:]]*$/\1/p' docker/db.Dockerfile | head -n 1)
    [ -n "$db_image" ] || fail "geen postgres-image in docker/db.Dockerfile"
    docker image inspect "$db_image" >/dev/null 2>&1 || must docker pull "$db_image"
    # Claim op de projectnaam: de containernaam is per Engine uniek. Alleen na een
    # geslaagde claim ruimt dit script het project ook weer op.
    [ -z "$(leftovers "$project" "")" ] || fail "project $project bestaat al; het script ruimt alleen eigen projecten op"
    docker create --name "$project-claim" --label "nl.aimm.verify=$project" \
        --entrypoint true "$db_image" >/dev/null || fail "kan projectnaam $project niet claimen"
    owned=1
    claim_volume "$project-claim"
    # Het eerste vrije poortpaar vanaf 8600: webpoort en databasepoort = webpoort + 10000;
    # werkinstanties gebruiken 8504-8599 en 18504-18599.
    # Reservering: een containernaam is per Engine uniek, dus `docker create` van
    # aimm-verify-poort-<webpoort> slaagt voor maar één run tegelijk en reserveert het
    # paar. Daarna schrijft docker/setup-env.sh, de enige generator van env-bestanden,
    # het env-bestand; het toetst eerst met zijn probecontainer of de Engine beide
    # poorten op 127.0.0.1 kan publiceren (exit 3: bezet). Het opruimen verwijdert de
    # reservering (label nl.aimm.verify).
    port=8600
    while :; do
        db_port=$((port + 10000))
        if reserve=$(docker create --name "aimm-verify-poort-$port" --label "nl.aimm.verify=$project" \
            --entrypoint true "$db_image" 2>&1); then
            claim_volume "aimm-verify-poort-$port"
            run sh docker/setup-env.sh --env-file "$env_file" --project "$project" --port "$port"
            case $rc in
                0) break ;;
                3) docker rm -fv "aimm-verify-poort-$port" >/dev/null 2>&1 ;;
                *) fail "setup-env.sh maakte geen env-bestand (exit $rc)" ;;
            esac
        else
            case $reserve in
                *"is already in use"* | *Conflict*) say "Poort $port is gereserveerd door een andere verify-run" ;;
                *)
                    printf '%s\n' "$reserve" | hide_lines >"$out"
                    stamp <"$out"
                    fail "kan poort $port niet reserveren via Docker"
                    ;;
            esac
        fi
        port=$((port + 1))
        [ "$port" -le 8699 ] || fail "geen vrij poortpaar in 8600-8699 / 18600-18699"
    done
    say "Poorten $port (web) en $db_port (db) gereserveerd (container aimm-verify-poort-$port)"
    [ "$(env_value COMPOSE_PROJECT_NAME) $(env_value AIMM_WEB_PORT) $(env_value AIMM_DB_PORT)" = "$project $port $db_port" ] ||
        fail "env-bestand van setup-env.sh past niet bij project $project en poorten $port/$db_port"
    host=$(env_value AIMM_HOSTNAME)
    AIMM_KEY=$(env_value AIMM_API_KEY)
    export AIMM_KEY
    AIMM_COOKIE=
    export AIMM_COOKIE
    origin="http://$host:$port"
    # shellcheck disable=SC2034 # voor de verify-scripts: web via de servicenaam
    web=http://web:3000
    say "Project $project, webpoort $port, databasepoort $db_port, hostnaam $host, web-origin $origin"
    say "dc = docker compose -p $project --env-file artifacts/.$verify_name-$started.env"
}
