#!/bin/sh
# Brengt de instantie van de hoofdmap (aimm-dev) na een merge naar de stand van main:
# eerst een back-up via de back-updienst, daarna bouwen, vooruit migreren (Alembic),
# opgeslagen leveringen hernormaliseren (`aimm leveringen hernormaliseren`, het aantal
# staat in het log), starten en wachten tot api en web gezond zijn en de API ready is. Daarna mogen er
# van het project alleen de draaiende diensten en hun images over zijn: oude images
# (dangling, label van het project) worden verwijderd, andere resten zijn een fout.
#
# Weigert zonder iets te wijzigen (exit 2, geen log) buiten de hoofdmap (een
# gekoppelde worktree), buiten branch main, met niet-gecommitte of niet-gevolgde
# bestanden in de deploy-invoer, of als main afwijkt van origin/main na git fetch.
# Deploy-invoer: de buildcontext uit .dockerignore (ook Markdown), compose.yaml en
# alles onder docker/. Andere lokale bestanden blijven onaangeroerd. Weigert ook
# als .env AIMM_BACKUP_DIR zet (alleen de echte instantie, main) en het databasevolume
# niet bestaat op de bereikte Docker Engine: dan is het de verkeerde Engine (bijvoorbeeld
# de host-Docker) en zou het script een lege aimm-dev starten. aimm-dev draait op de
# agent-Engine: deploy in de PromptManager-runner, of met DOCKER_HOST naar die Engine.
#
# Bij een fout stopt het (exit 1) met de reden en het pad van de back-up. Er volgt geen
# automatisch herstel; herstel blijft handmatig (README: Back-up en herstel). Zonder
# databasevolume (nieuw project) of zonder enig schema is er niets te back-uppen; met
# --require-backup (scripts/release.sh) is dat een fout: zonder volume weigert het
# (exit 2, niets gewijzigd), zonder schema stopt het (exit 1) vóór het bouwen.
# Een tweede run zonder nieuwe commits wijzigt niets behalve een nieuwe back-up.
# Log: artifacts/deploy-<UTC>.log. Elke Compose-aanroep gaat naar het project en de
# .env van deze map; geheimen komen niet in het log.
#
# --check controleert alleen dezelfde voorwaarden (scripts/release.sh, vóór de merge):
# exit 0 of de weigering met exit 2, zonder log, build, start, migratie of back-up. Het
# eist niet dat main gelijk is aan origin/main; dat volgt bij de echte deploy na de push.
#
# Gebruik vanuit de hoofdmap: sh scripts/deploy.sh [--check] [--require-backup]
set -u

usage() {
    echo "Gebruik: sh scripts/deploy.sh [--check] [--require-backup]" >&2
    exit 2
}
check_only=
require_backup=
for arg in "$@"; do
    case $arg in
        --check) [ -z "$check_only" ] || usage; check_only=1 ;;
        --require-backup) [ -z "$require_backup" ] || usage; require_backup=1 ;;
        *) usage ;;
    esac
done

# Alleen de .env van deze map bepaalt de Compose-variabelen: een geëxporteerde
# variabele zou daar voorrang op krijgen.
unset COMPOSE_PROJECT_NAME COMPOSE_FILE COMPOSE_PROFILES COMPOSE_ENV_FILES \
    AIMM_WEB_PORT AIMM_DB_PORT AIMM_HOSTNAME AIMM_API_URL AIMM_API_KEY AIMM_SESSION_DAYS AIMM_LOCAL_TRUST \
    AIMM_PRIVATE_ORIGIN AIMM_DB_APP_PASSWORD AIMM_DB_TEST_PASSWORD POSTGRES_USER POSTGRES_PASSWORD \
    POSTGRES_DB LOG_LEVEL AIMM_BACKUP_DIR EODHD_API_KEY EODHD_BASE_URL
# Zonder de standaard provenance-attestatie (met bouwtijd) krijgt een build met gelijke
# inhoud hetzelfde image-ID; anders zou elke run de images vernieuwen.
BUILDX_NO_DEFAULT_ATTESTATIONS=1
export BUILDX_NO_DEFAULT_ATTESTATIONS

refuse() {
    echo "Geweigerd: $*" >&2
    echo "Er is niets gewijzigd." >&2
    exit 2
}

root=$(cd "$(dirname "$0")/.." && pwd -P) || refuse "map van het script niet te bepalen"
cd "$root" || refuse "kan niet naar $root"

# --- Voorwaarden: alleen lezen (en git fetch), nog geen log.
top=$(git rev-parse --show-toplevel 2>/dev/null) || refuse "$root is geen Git-werkmap"
[ "$top" = "$root" ] || refuse "het script hoort bij $top, niet bij $root"
git_dir=$(git rev-parse --path-format=absolute --git-dir)
common_dir=$(git rev-parse --path-format=absolute --git-common-dir)
[ "$git_dir" = "$common_dir" ] ||
    refuse "$root is een gekoppelde worktree, niet de hoofdmap; draai het script in de hoofdmap"
branch=$(git symbolic-ref -q --short HEAD)
[ "$branch" = main ] || refuse "de hoofdmap staat op ${branch:-een losse HEAD}, niet op main"
# Gedeelde definitie van deploy-invoer, ook voor release.sh via --check:
# compose.yaml en docker/ plus de buildcontext. Verwerk de regels van de huidige
# .dockerignore op volgorde, inclusief uitsluitingen binnen backend/ en frontend/.
[ "$(grep -v -e '^#' -e '^[[:space:]]*$' .dockerignore 2>/dev/null | head -n 1)" = '*' ] ||
    refuse ".dockerignore begint niet met *; de buildcontext is niet te bepalen"
in_deploy_input() { # pad; een samengevatte map eindigt op /
    dir=
    case $1 in */) dir=${1%/}; set -- "$dir" ;; esac
    case $1 in compose.yaml | compose.yaml/* | docker | docker/*) return 0 ;; esac
    included=1
    while IFS= read -r entry || [ -n "$entry" ]; do
        case $entry in '' | \#*) continue ;; esac
        take=0
        case $entry in !*) take=1; entry=${entry#!} ;; esac
        entry=${entry%/}
        entry=${entry#/}
        # Een regel geldt ook voor de kinderen van een gematchte map. **/ mag
        # nul mappen matchen (bijvoorbeeld .env direct onder de contextroot).
        candidate=$1
        while :; do
            # shellcheck disable=SC2254 # patroon uit .dockerignore
            case $candidate in $entry) included=$take; break ;; esac
            case $entry in
                \*\*/*)
                    # shellcheck disable=SC2254
                    case $candidate in ${entry#**/}) included=$take; break ;; esac
                    ;;
            esac
            case $candidate in */*) candidate=${candidate%/*} ;; *) break ;; esac
        done
    done <.dockerignore
    [ "$included" -eq 0 ] || return 0
    [ -n "$dir" ] || return 1
    # Een uitgesloten map telt toch mee als een !-regel iets eronder kan opnemen;
    # bij een patroon is dat niet uit te sluiten, dus dicht falen.
    while IFS= read -r entry || [ -n "$entry" ]; do
        case $entry in !*) entry=${entry#!}; entry=${entry#/} ;; *) continue ;; esac
        case $entry in "$dir"/* | *[*?[]*) return 0 ;; esac
    done <.dockerignore
    return 1
}
# Ook genegeerde bestanden tellen mee: Git-ignore begrenst de Dockercontext niet.
# Met --untracked-files=normal (expliciet: status.showUntrackedFiles mag niets verbergen) vat Git een niet-gevolgde of genegeerde map samen tot
# één pad met /; de inhoud van bijvoorbeeld node_modules hoeft niet langs .dockerignore.
# -z: paden letterlijk, zonder de aanhalingstekens die Git bij een spatie zet; een
# regelovergang in een naam wordt \001, zodat elk pad één regel blijft.
changes=$(git status --porcelain -z --untracked-files=normal --ignored=traditional --no-renames | tr '\n\0' '\001\n' |
    sed 's/^...//' |
    while IFS= read -r path; do
        in_deploy_input "$path" && printf '%s\n' "$path"
    done)
if [ -n "$changes" ]; then
    printf '%s\n' "$changes" | head -n 20 >&2
    refuse "niet-gecommitte of niet-gevolgde bestanden in de deploy-invoer (hierboven); commit of verplaats ze eerst"
fi
git fetch --quiet origin main || refuse "origin/main is niet op te halen (git fetch origin main)"
head=$(git rev-parse HEAD)
remote=$(git rev-parse --verify -q refs/remotes/origin/main) || refuse "geen origin/main na git fetch"
if [ -z "$check_only" ] && [ "$head" != "$remote" ]; then
    counts=$(git rev-list --left-right --count "$head...$remote")
    refuse "main ($(git rev-parse --short "$head")) wijkt af van origin/main ($(git rev-parse --short "$remote")): ${counts%%[[:space:]]*} vóór, ${counts##*[[:space:]]} achter; pull of push eerst"
fi
[ -f .env ] || refuse "geen .env in $root; installeer eerst volgens de README"
project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' .env | tail -n 1)
[ -n "$project" ] || refuse "geen COMPOSE_PROJECT_NAME in .env"
backup_dir=$(sed -n 's/^AIMM_BACKUP_DIR=//p' .env | tail -n 1)
docker info >/dev/null 2>&1 || refuse "Docker Engine onbereikbaar (DOCKER_HOST=${DOCKER_HOST:-standaard})"
db_volume=$(docker volume ls -q --filter "name=^${project}_db-data\$") ||
    refuse "volumes op de Docker Engine niet leesbaar (DOCKER_HOST=${DOCKER_HOST:-standaard})"
if [ -n "$backup_dir" ] && [ -z "$db_volume" ]; then
    refuse ".env zet AIMM_BACKUP_DIR (de echte instantie), maar het volume ${project}_db-data bestaat niet op de bereikte Docker Engine (DOCKER_HOST=${DOCKER_HOST:-standaard}); dat is waarschijnlijk de verkeerde Engine. Deploy in de PromptManager-runner, of met DOCKER_HOST naar de agent-Engine"
fi
if [ -n "$require_backup" ] && [ -z "$db_volume" ]; then
    refuse "--require-backup, maar het volume ${project}_db-data bestaat niet op de bereikte Docker Engine (DOCKER_HOST=${DOCKER_HOST:-standaard}); zonder database is er geen back-up"
fi
if [ -n "$check_only" ]; then
    echo "Voorcontrole geslaagd: $project kan deployen vanaf main ($(git rev-parse --short HEAD))"
    exit 0
fi

mkdir -p artifacts || refuse "kan artifacts/ niet aanmaken"
started=$(date -u +%Y%m%dT%H%M%SZ)
log="$root/artifacts/deploy-$started.log"
(set -C && : >"$log") 2>/dev/null || refuse "log $log bestaat al: er is in dezelfde seconde een andere deploy gestart"

# --- Vanaf hier wijzigt het script de instantie; elke fout stopt met de back-up erbij.
out="$root/artifacts/.deploy-$started.out"
rc_file="$root/artifacts/.deploy-$started.rc"
step=0
backup_note="niet gemaakt; er is nog niets gebouwd of gemigreerd"

ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }

say() { printf '%s %s\n' "$(ts)" "$*" | tee -a "$log"; }

stamp() {
    while IFS= read -r line || [ -n "$line" ]; do
        printf '%s   %s\n' "$(ts)" "$line"
    done | tee -a "$log"
}

dc() { ${dc_limit-} docker compose -f "$root/compose.yaml" --project-directory "$root" -p "$project" --env-file "$root/.env" "$@"; }

fail() {
    say "DEPLOY MISLUKT in stap $step: $*"
    say "Back-up: $backup_note"
    say "Er volgt geen automatisch herstel; herstel handmatig volgens README, Back-up en herstel."
    say "--- docker compose ps -a"
    dc ps -a 2>&1 | stamp
    say "Log: $log"
    exit 1
}
trap 'rm -f "$out" "$rc_file"' EXIT
trap 'fail "afgebroken"' HUP INT TERM

begin() {
    step=$((step + 1))
    say "=== Stap $step: $*"
}

# Voert een commando uit; uitvoer naar terminal en log, en ruw naar $out.
run() {
    say "\$ $*"
    { "$@" 2>&1; echo $? >"$rc_file"; } </dev/null | tee "$out" | stamp
    rc=$(cat "$rc_file")
    say "  exit $rc"
    return "$rc"
}

must() { run "$@" || fail "exitstatus $rc voor: $*"; }

# SQL als migratierol in de db-container, zonder opmaak; alleen voor korte waarden.
# Met dc_limit="timeout 5" stopt een hangende vraag na 5 s met exit 124.
sql() { dc exec -T db sh -c 'psql -X -q -At -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$1"' sh "$1"; }

say "AIMM deploy van $project; log: $log"
say "Commit $(git log -1 --format='%h %s') (gelijk aan origin/main)"

begin "Back-up via de back-updienst"
if [ -z "$db_volume" ]; then
    say "Geen databasevolume ${project}_db-data: nieuw project, geen back-up nodig"
    backup_note="geen (nieuw project zonder database)"
else
    # Met de bestaande images en containers: nog niets bouwen of vervangen.
    must dc up -d --wait --wait-timeout 120 --no-build --no-recreate db backup
    schema=$(sql "SELECT to_regclass('backup.jobs') IS NOT NULL, to_regclass('public.alembic_version') IS NOT NULL") ||
        fail "database niet leesbaar"
    case $schema in
        "f|f")
            [ -z "$require_backup" ] || fail "database zonder schema: geen back-up mogelijk, en --require-backup eist er een"
            say "Database zonder schema: niets te back-uppen"
            backup_note="geen (database zonder schema)"
            ;;
        "t|t")
            # Hoogstens één open aanvraag (ux_jobs_one_open): wacht tot een lopende klaar is.
            deadline=$(($(date +%s) + 120))
            while :; do
                id=$(sql "INSERT INTO backup.jobs (kind) VALUES ('manual') ON CONFLICT DO NOTHING RETURNING id") ||
                    fail "kan geen back-up aanvragen"
                [ -z "$id" ] || break
                [ "$(date +%s)" -lt "$deadline" ] || fail "er loopt al 120 s een andere aanvraag van de back-updienst"
                sleep 2
            done
            say "Back-up aangevraagd (backup.jobs $id)"
            deadline=$(($(date +%s) + 600))
            while :; do
                # Een vraag die niet op tijd antwoordt, telt als nog niet klaar.
                job=$(dc_limit="timeout 5" sql "SELECT status, coalesce(file, ''), coalesce(message, '') FROM backup.jobs WHERE id = $id") ||
                    [ $? -eq 124 ] || fail "status van de back-up niet leesbaar"
                case $job in
                    "succeeded|"*) break ;;
                    "failed|"*) fail "back-up mislukt: ${job#failed|}" ;;
                esac
                if [ "$(date +%s)" -ge "$deadline" ]; then
                    # Een blijvend open aanvraag zou het beheermenu blokkeren.
                    dc_limit="timeout 5" sql "UPDATE backup.jobs SET status = 'failed', finished_at = now(),
                        message = 'Deploy: niet op tijd verwerkt' WHERE id = $id AND status = 'requested'" >/dev/null 2>&1
                    fail "back-up niet klaar binnen 600 s; draait de dienst backup? (docker compose logs backup)"
                fi
                sleep 2
            done
            file=$(printf '%s' "$job" | cut -d'|' -f2)
            if [ -n "$backup_dir" ]; then
                backup_note="$backup_dir/$file (hostpad van de Docker Engine)"
            else
                backup_note="$file in het volume ${project}_backups (/backups in de dienst backup)"
            fi
            say "Back-up gemaakt: $backup_note"
            ;;
        *) fail "geen back-upmechanisme in de database (schema backup ontbreekt); maak eerst handmatig een back-up" ;;
    esac
fi

begin "Images bouwen"
must dc build

begin "Database starten en vooruit migreren"
must dc up -d --wait --wait-timeout 120 db
must dc run --rm -T migrate

# Een leespad leest alleen wat de normalisatie opsloeg (bugfix trage-leesrequests): vóór de
# nieuwe API start, normaliseert de nieuwe image opgeslagen leveringen zonder
# leveranciersrequest; de oude API staat dan stil, zodat geen import ertussen valt.
begin "Opgeslagen leveringen hernormaliseren"
must dc stop api
must dc run --rm -T --no-deps api aimm leveringen hernormaliseren

begin "Stack starten en wachten tot api en web gezond zijn"
must dc up -d --wait --wait-timeout 180 --remove-orphans
must dc exec -T web node -e "fetch('http://api:8000/health/ready').then(async (r) => { console.log(r.status, await r.text()); process.exit(r.ok ? 0 : 1); }, (e) => { console.log('fout', e.message); process.exit(1); })"

begin "Oude images opruimen en resten controleren"
must docker image prune -f --filter "label=com.docker.compose.project=$project"
services=$(dc config --services | sort | tr '\n' ' ')
containers=$(docker ps -a --filter "label=com.docker.compose.project=$project" \
    --format '{{.Label "com.docker.compose.service"}} {{.State}}' | sort)
say "Containers van $project:"
printf '%s\n' "$containers" | stamp
[ "$(printf '%s\n' "$containers" | awk '$2 == "running" { print $1 }' | tr '\n' ' ')" = "$services" ] &&
    [ "$(printf '%s\n' "$containers" | wc -l)" -eq "$(printf '%s' "$services" | wc -w)" ] ||
    fail "de stack draait op de nieuwe stand, maar de containers zijn niet precies de draaiende diensten ($services)"
dangling=$(docker images -q --filter dangling=true --filter "label=com.docker.compose.project=$project")
[ -z "$dangling" ] || fail "de stack draait op de nieuwe stand, maar oude images zijn niet verwijderd: $dangling"
must docker images --filter "reference=$project-*" --format '{{.Repository}} {{.ID}} {{.CreatedSince}}'

say "DEPLOY GESLAAGD: $project op $(git rev-parse --short HEAD); back-up: $backup_note"
say "Log: $log"
