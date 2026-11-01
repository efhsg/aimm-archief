#!/bin/sh
# Maakt een ontbrekende .env voor deze worktree. Een bestaande .env wordt nooit
# overschreven: ontbreken daarin alleen de geheimen van stap 1b (API-sleutel en
# databasewachtwoorden van de applicatie- en testrol), dan voegt het script die toe
# en laat het elke bestaande waarde staan.
# De projectnaam volgt altijd uit de mapnaam, nooit uit het soort checkout:
#   map aimm:          COMPOSE_PROJECT_NAME=aimm-dev, poort 8504
#   elke andere map:   COMPOSE_PROJECT_NAME=aimm-<map> (een voorvoegsel aimm- telt niet
#                      dubbel: aimm-f11 wordt aimm-f11), eerste vrije poort vanaf 8505
# Zo krijgt ook een losse clone een eigen project en raakt die nooit het volume van main.
# Vrij betekent: niet in de .env van een andere worktree en publiceerbaar op 127.0.0.1.
# Dat laatste toetst een korte probecontainer op dezelfde Docker Engine die de stack
# start; `ss` zou in de PromptManager-runner alleen het eigen netwerk zien. Is de poort
# van main bezet of de Engine onbereikbaar, dan stopt het script zonder .env (exit 1).
# Gebruik vanuit de worktree: sh docker/setup-env.sh
set -eu

root=$(git rev-parse --show-toplevel)
env_file="$root/.env"

# 256 bits uit /dev/urandom als 64 hextekens.
secret() { od -An -N32 -tx1 /dev/urandom | tr -d ' \n'; }

# Geheimen sinds stap 1b. Een bestaande waarde blijft; rotatie: zie README.
secrets_1b="AIMM_API_KEY AIMM_DB_APP_PASSWORD AIMM_DB_TEST_PASSWORD"

umask 077

if [ -e "$env_file" ]; then
    added=""
    # Een laatste regel zonder regeleinde zou met de nieuwe regel versmelten.
    [ -z "$(tail -c 1 "$env_file")" ] || echo >>"$env_file"
    for name in $secrets_1b; do
        if ! grep -q "^$name=" "$env_file"; then
            printf '%s=%s\n' "$name" "$(secret)" >>"$env_file"
            added="$added $name"
        fi
    done
    if [ -n "$added" ]; then
        echo ".env bestaat al; alleen ontbrekende geheimen toegevoegd:$added ($env_file)"
    else
        echo ".env bestaat al en blijft ongewijzigd: $env_file"
    fi
    exit 0
fi

reserved_ports() {
    git -C "$root" worktree list --porcelain | sed -n 's/^worktree //p' | while IFS= read -r tree; do
        if [ "$tree" != "$root" ] && [ -f "$tree/.env" ]; then
            sed -n 's/^AIMM_WEB_PORT=\([0-9][0-9]*\)$/\1/p' "$tree/.env"
        fi
    done
}

# De db-image uit compose.yaml dient als probe; die is voor de stack toch nodig.
probe_image=$(sed -n 's/^[[:space:]]*image:[[:space:]]*\(postgres:[^[:space:]]*\)[[:space:]]*$/\1/p' "$root/compose.yaml" | head -n 1)
if [ -z "$probe_image" ]; then
    echo "Geen postgres-image gevonden in $root/compose.yaml." >&2
    exit 1
fi

# 0: de Engine kan 127.0.0.1:<poort> publiceren. 1: bezet, op de host of door een
# andere container. Elke andere fout stopt het script: dan is niets aangetoond.
port_free() {
    if probe=$(docker run --rm --pull missing --cap-drop ALL -p "127.0.0.1:$1:5432" \
        --entrypoint true "$probe_image" 2>&1); then
        return 0
    fi
    case $probe in
        *"address already in use"* | *"port is already allocated"*) return 1 ;;
    esac
    echo "Poort $1 is niet te controleren via Docker:" >&2
    printf '%s\n' "$probe" >&2
    exit 1
}

if ! docker info >/dev/null 2>&1; then
    echo "Docker Engine onbereikbaar (DOCKER_HOST=${DOCKER_HOST:-standaard}); poorten zijn niet te controleren." >&2
    exit 1
fi

dir_name=$(basename "$root")
if [ "$dir_name" = aimm ]; then
    project=aimm-dev
    port=8504
    if ! port_free "$port"; then
        echo "Poort $port op 127.0.0.1 is bezet; main gebruikt vast $port. Stop wat die poort gebruikt" >&2
        echo "(docker ps, of een hostproces) en draai dit script opnieuw. Geen .env aangemaakt." >&2
        exit 1
    fi
else
    suffix=$(printf '%s\n' "$dir_name" | sed 's/^aimm-//' | tr 'A-Z' 'a-z' | tr -c 'a-z0-9\n' '-' | sed 's/^-*//; s/-*$//')
    if [ -z "$suffix" ]; then
        echo "Kan geen suffix afleiden uit de mapnaam: $root" >&2
        exit 1
    fi
    case $suffix in
        dev | verify-*)
            # aimm-dev hoort bij de map aimm; aimm-verify-* zijn wegwerpprojecten van verify-1b.sh.
            echo "Mapnaam $dir_name geeft projectnaam aimm-$suffix, die gereserveerd is; kies een andere mapnaam." >&2
            exit 1
            ;;
    esac
    project="aimm-$suffix"
    taken=$(reserved_ports | sort -un)
    port=8505
    while printf '%s\n' "$taken" | grep -qx "$port" || ! port_free "$port"; do
        port=$((port + 1))
        if [ "$port" -gt 8599 ]; then
            echo "Geen vrije poort in 8505-8599; geen .env aangemaakt." >&2
            exit 1
        fi
    done
fi

password=$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')
hostname="$project.localhost"

set -C  # noclobber: nooit een .env overschrijven die intussen is ontstaan
cat > "$env_file" <<ENV
# Gemaakt door docker/setup-env.sh; zie .env.example voor de betekenis.
COMPOSE_PROJECT_NAME=$project
AIMM_WEB_PORT=$port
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

echo ".env aangemaakt: $env_file"
echo "  COMPOSE_PROJECT_NAME=$project"
echo "  URL: http://$hostname:$port"
