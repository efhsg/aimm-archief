#!/bin/sh
# Maakt een ontbrekende .env voor deze worktree; een bestaande .env blijft ongemoeid.
#   main:     COMPOSE_PROJECT_NAME=aimm-dev, poort 8504
#   worktree: COMPOSE_PROJECT_NAME=aimm-<suffix>, eerste vrije poort vanaf 8505
# Vrij betekent: niet in de .env van een andere worktree en niet in gebruik op de host.
# Gebruik vanuit de worktree: sh docker/setup-env.sh
set -eu

root=$(git rev-parse --show-toplevel)
env_file="$root/.env"

if [ -e "$env_file" ]; then
    echo ".env bestaat al en blijft ongewijzigd: $env_file"
    exit 0
fi

git_dir=$(git -C "$root" rev-parse --path-format=absolute --git-dir)
common_dir=$(git -C "$root" rev-parse --path-format=absolute --git-common-dir)

reserved_ports() {
    git -C "$root" worktree list --porcelain | sed -n 's/^worktree //p' | while IFS= read -r tree; do
        if [ "$tree" != "$root" ] && [ -f "$tree/.env" ]; then
            sed -n 's/^AIMM_WEB_PORT=\([0-9][0-9]*\)$/\1/p' "$tree/.env"
        fi
    done
    if command -v ss >/dev/null 2>&1; then
        ss -Hltn | awk '{ n = split($4, part, ":"); print part[n] }'
    else
        echo "Let op: 'ss' ontbreekt; poorten in gebruik op de host zijn niet gecontroleerd." >&2
    fi
}

if [ "$git_dir" = "$common_dir" ]; then
    project=aimm-dev
    port=8504
else
    suffix=$(basename "$root" | sed 's/^aimm-//' | tr 'A-Z' 'a-z' | tr -c 'a-z0-9\n' '-' | sed 's/^-*//; s/-*$//')
    if [ -z "$suffix" ]; then
        echo "Kan geen suffix afleiden uit de mapnaam: $root" >&2
        exit 1
    fi
    project="aimm-$suffix"
    taken=$(reserved_ports | sort -un)
    port=8505
    while printf '%s\n' "$taken" | grep -qx "$port"; do
        port=$((port + 1))
    done
fi

password=$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')
hostname="$project.localhost"

umask 077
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
ENV

echo ".env aangemaakt: $env_file"
echo "  COMPOSE_PROJECT_NAME=$project"
echo "  URL: http://$hostname:$port"
