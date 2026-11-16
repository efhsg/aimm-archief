#!/bin/sh
# De enige generator van env-bestanden: de .env van een worktree of main, en met
# opties het env-bestand van een verify-wegwerpproject (scripts/verify-lib.sh).
#
# Zonder opties maakt het een ontbrekende .env voor deze worktree. Een bestaande .env
# wordt nooit overschreven: ontbreken daarin alleen de geheimen van stap 1b
# (API-sleutel en databasewachtwoorden van de applicatie- en testrol) of AIMM_DB_PORT,
# dan voegt het script die toe en laat het elke bestaande waarde staan.
# Elke nieuwe projectnaam is aimm-<mapnaam>-<4 hex van SHA-256 van het absolute pad>.
# De mapnaam wordt genormaliseerd naar kleine letters, cijfers en streepjes.
# aimm-dev blijft alleen behouden in de bestaande .env van main; setup genereert
# die naam nooit. De padhash onderscheidt ook clones met dezelfde mapnaam; vier
# hextekens sluiten botsingen tussen andere nieuwe projecten niet volledig uit.
# Poorten komen in paren: databasepoort = webpoort + 10000. Gekozen wordt het eerste
# paar vanaf 8505/18505 waarvan geen van beide poorten in de .env van een andere
# worktree staat en beide publiceerbaar zijn op 127.0.0.1. Dat laatste toetst een
# korte probecontainer op dezelfde Docker Engine die de stack start; `ss` zou in de
# PromptManager-runner alleen het eigen netwerk zien. Een ontbrekende AIMM_DB_PORT in
# een bestaande .env wordt AIMM_WEB_PORT + 10000, alleen als die poort ook zo vrij is.
# Is de Engine onbereikbaar terwijl een poort gekozen moet worden, dan stopt het
# script zonder iets te schrijven (exit 1).
# AIMM_DB_TEST_AS_APP=1 (de testrol mag omschakelen naar de applicatierol, zie
# docker/db-init.sh) komt in elk env-bestand behalve de .env van de hoofdmap (main,
# aimm-dev) en een env-bestand met COMPOSE_PROJECT_NAME=aimm-dev. Het doelbestand wordt
# eerst gecanonicaliseerd (realpath: relatief, absoluut en via een symlink geven hetzelfde
# pad), en vergeleken met de .env van de hoofdmap, ook vanuit een gekoppelde worktree.
# --project aimm-dev wordt geweigerd. Een nieuwe .env van de hoofdmap krijgt ook
# AIMM_CODEX_VOLUME=aimm-codex en AIMM_CODEX_EXTERNAL=true, zodat de dienst api het
# externe volume met de Codex-login koppelt; een bestaande .env krijgt ze niet. In een bestaande .env van een gekoppelde worktree
# vult het script een ontbrekende waarde aan; dat geldt pas voor een nieuw databasevolume
# (README).
#
# Opties (verify): --env-file PAD (doelbestand in plaats van .env), --project NAAM
# (in plaats van de naamformule; ook .promptmanager/compose-setup.sh) en --port
# WEBPOORT (vast poortpaar WEBPOORT en WEBPOORT + 10000). Met een optie maakt het
# script alleen een nieuw bestand: bestaat het doelbestand al, dan stopt het zonder te
# schrijven (exit 1). Met --port leest het geen .env van andere worktrees (de aanroeper
# reserveert de poorten) en toetst de probecontainer alleen dat paar; is een van beide
# bezet, dan exit 3 zonder bestand.
#
# Gebruik vanuit de worktree: sh docker/setup-env.sh
#   [--env-file PAD] [--project NAAM] [--port WEBPOORT]
set -eu

usage() {
    echo "Gebruik: sh docker/setup-env.sh [--env-file PAD] [--project NAAM] [--port WEBPOORT]" >&2
    exit 2
}

root=$(git rev-parse --show-toplevel)
env_file="$root/.env"
project=
fixed_port=
with_options=
while [ $# -gt 0 ]; do
    [ $# -ge 2 ] || usage
    case $1 in
        --env-file) env_file=$2 ;;
        --project) project=$2 ;;
        --port) fixed_port=$2 ;;
        *) usage ;;
    esac
    with_options=1
    shift 2
done
# Een projectnaam van Compose; een vaste webpoort met een databasepoort tot 65535.
case $project in
    *[!a-z0-9_-]* | [_-]*) echo "Ongeldige projectnaam: $project" >&2; exit 2 ;;
esac
case $fixed_port in
    *[!0-9]* | 0*) echo "Ongeldige webpoort: $fixed_port" >&2; exit 2 ;;
esac
if [ -n "$fixed_port" ] && [ "$fixed_port" -gt 55535 ]; then
    echo "Webpoort $fixed_port te hoog: databasepoort zou boven 65535 komen." >&2
    exit 2
fi

# setup-env genereert aimm-dev nooit; die naam staat alleen in de bestaande .env van main.
if [ "$project" = aimm-dev ]; then
    echo "Geweigerd: --project aimm-dev; die naam blijft voorbehouden aan de .env van main." >&2
    exit 2
fi

# Geïsoleerd: elk doelbestand behalve de .env van de hoofdmap (main, aimm-dev) en een
# bestand van project aimm-dev. Vóór elke schrijfactie, op gecanonicaliseerde paden: een
# relatief of absoluut pad of een (ook nog loze) symlink naar die .env telt als die .env.
# De hoofdmap is de eerste regel van `git worktree list`, ook vanuit een gekoppelde worktree.
main_root=$(git -C "$root" worktree list --porcelain | sed -n '1s/^worktree //p')
target=$(realpath -m -- "$env_file")
main_env=$(realpath -m -- "$main_root/.env")
isolated=1
for_main=
[ "$target" != "$main_env" ] || for_main=1
if [ -z "$main_root" ] || [ -n "$for_main" ]; then
    isolated=
elif [ -f "$env_file" ] &&
    [ "$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' "$env_file" | tail -n 1)" = aimm-dev ]; then
    isolated=
fi

# 256 bits uit /dev/urandom als 64 hextekens.
secret() { od -An -N32 -tx1 /dev/urandom | tr -d ' \n'; }

# Geheimen sinds stap 1b. Een bestaande waarde blijft; rotatie: zie README.
secrets_1b="AIMM_API_KEY AIMM_DB_APP_PASSWORD AIMM_DB_TEST_PASSWORD"

umask 077

# Web- en databasepoorten uit de .env van de andere worktrees. Zonder AIMM_DB_PORT
# geldt de afgeleide databasepoort (webpoort + 10000) ook als bezet.
reserved_ports() {
    git -C "$root" worktree list --porcelain | sed -n 's/^worktree //p' | while IFS= read -r tree; do
        if [ "$tree" != "$root" ] && [ -f "$tree/.env" ]; then
            awk -F= '/^AIMM_WEB_PORT=[0-9]+$/ { print $2; print $2 + 10000 }
                /^AIMM_DB_PORT=[0-9]+$/ { print $2 }' "$tree/.env"
        fi
    done | sort -un
}

is_reserved() { printf '%s\n' "$taken" | grep -qx "$1"; }

# De basisimage van de db-stage dient als probe; die is voor de stack toch nodig.
probe_image=$(sed -n 's/^FROM[[:space:]]\{1,\}\(postgres:[^[:space:]]*\)[[:space:]]\{1,\}AS db[[:space:]]*$/\1/p' "$root/docker/db.Dockerfile" | head -n 1)

require_docker() {
    if [ -z "$probe_image" ]; then
        echo "Geen postgres-image gevonden in $root/docker/db.Dockerfile." >&2
        exit 1
    fi
    if ! docker info >/dev/null 2>&1; then
        echo "Docker Engine onbereikbaar (DOCKER_HOST=${DOCKER_HOST:-standaard}); poorten zijn niet te controleren." >&2
        exit 1
    fi
}

# 0: de Engine kan alle opgegeven poorten op 127.0.0.1 publiceren (één probe).
# 1: minstens één is bezet, op de host of door een andere container. Elke andere
# fout stopt het script: dan is niets aangetoond.
port_free() {
    publish=
    target=5432
    for p in "$@"; do
        publish="$publish -p 127.0.0.1:$p:$target"
        target=$((target + 1))
    done
    # shellcheck disable=SC2086 # $publish bevat bewust meerdere argumenten
    if probe=$(docker run --rm --pull missing --cap-drop ALL $publish \
        --entrypoint true "$probe_image" 2>&1); then
        return 0
    fi
    case $probe in
        *"address already in use"* | *"port is already allocated"*) return 1 ;;
    esac
    echo "Poort $* is niet te controleren via Docker:" >&2
    printf '%s\n' "$probe" >&2
    exit 1
}

# Met --port reserveert de aanroeper de poorten; de .env van andere worktrees blijft ongelezen.
taken=
[ -n "$fixed_port" ] || taken=$(reserved_ports)

if [ -e "$env_file" ] && [ -n "$with_options" ]; then
    echo "$env_file bestaat al; met opties maakt setup-env alleen een nieuw bestand. Ongewijzigd." >&2
    exit 1
fi

if [ -e "$env_file" ]; then
    # Eerst de databasepoort bepalen en toetsen: bij een fout blijft .env ongewijzigd.
    db_port=
    if ! grep -q '^AIMM_DB_PORT=' "$env_file"; then
        web_port=$(sed -n 's/^AIMM_WEB_PORT=\([0-9][0-9]*\)$/\1/p' "$env_file" | tail -n 1)
        if [ -z "$web_port" ]; then
            echo "Geen geldige AIMM_WEB_PORT in $env_file; AIMM_DB_PORT is niet af te leiden. .env ongewijzigd." >&2
            exit 1
        fi
        db_port=$((web_port + 10000))
        require_docker
        if is_reserved "$db_port" || ! port_free "$db_port"; then
            echo "Databasepoort $db_port (AIMM_WEB_PORT + 10000) is bezet; .env ongewijzigd." >&2
            echo "Zet zelf een vrije AIMM_DB_PORT in $env_file." >&2
            exit 1
        fi
    fi
    added=""
    # Een laatste regel zonder regeleinde zou met de nieuwe regel versmelten.
    [ -z "$(tail -c 1 "$env_file")" ] || echo >>"$env_file"
    for name in $secrets_1b; do
        if ! grep -q "^$name=" "$env_file"; then
            printf '%s=%s\n' "$name" "$(secret)" >>"$env_file"
            added="$added $name"
        fi
    done
    if [ -n "$db_port" ]; then
        printf 'AIMM_DB_PORT=%s\n' "$db_port" >>"$env_file"
        added="$added AIMM_DB_PORT"
    fi
    if [ -n "$isolated" ] && ! grep -q '^AIMM_DB_TEST_AS_APP=' "$env_file"; then
        echo 'AIMM_DB_TEST_AS_APP=1' >>"$env_file"
        added="$added AIMM_DB_TEST_AS_APP"
    fi
    if [ -n "$added" ]; then
        echo ".env bestaat al; alleen ontbrekende waarden toegevoegd:$added ($env_file)"
    else
        echo ".env bestaat al en blijft ongewijzigd: $env_file"
    fi
    exit 0
fi

require_docker

if [ -z "$project" ]; then
    dir_name=$(basename "$root")
    suffix=$(printf '%s\n' "$dir_name" | tr 'A-Z' 'a-z' | tr -c 'a-z0-9\n' '-' | sed 's/^-*//; s/-*$//')
    if [ -z "$suffix" ]; then
        echo "Kan geen suffix afleiden uit de mapnaam: $root" >&2
        exit 1
    fi
    path_hash=$(printf '%s' "$root" | sha256sum | cut -c 1-4)
    project="aimm-$suffix-$path_hash"
fi
if [ -n "$fixed_port" ]; then
    port=$fixed_port
    if ! port_free "$port" "$((port + 10000))"; then
        echo "Poort $port of $((port + 10000)) is bezet; geen bestand aangemaakt." >&2
        exit 3
    fi
else
    port=8505
    while is_reserved "$port" || is_reserved "$((port + 10000))" ||
        ! port_free "$port" "$((port + 10000))"; do
        port=$((port + 1))
        if [ "$port" -gt 8599 ]; then
            echo "Geen vrij poortpaar in 8505-8599 / 18505-18599; geen .env aangemaakt." >&2
            exit 1
        fi
    done
fi
db_port=$((port + 10000))

password=$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')
hostname="$project.localhost"

set -C  # noclobber: nooit een bestand overschrijven dat intussen is ontstaan
cat > "$env_file" <<ENV
# Gemaakt door docker/setup-env.sh; zie .env.example voor de betekenis.
COMPOSE_PROJECT_NAME=$project
AIMM_WEB_PORT=$port
AIMM_DB_PORT=$db_port
AIMM_HOSTNAME=$hostname
POSTGRES_USER=aimm
POSTGRES_PASSWORD=$password
POSTGRES_DB=aimm
LOG_LEVEL=INFO
AIMM_API_URL=http://api:8000
AIMM_API_KEY=$(secret)
AIMM_DB_APP_PASSWORD=$(secret)
AIMM_DB_TEST_PASSWORD=$(secret)
ENV
[ -z "$isolated" ] || echo 'AIMM_DB_TEST_AS_APP=1' >>"$env_file"
# Alleen de hoofdmap koppelt het externe volume met de Codex-login (README: Codex-login).
if [ -n "$for_main" ]; then
    printf 'AIMM_CODEX_VOLUME=aimm-codex\nAIMM_CODEX_EXTERNAL=true\n' >>"$env_file"
fi

echo ".env aangemaakt: $env_file"
echo "  COMPOSE_PROJECT_NAME=$project"
echo "  URL: http://$hostname:$port"
echo "  Database vanaf de host: 127.0.0.1:$db_port"
