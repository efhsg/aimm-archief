#!/bin/sh
# Acceptatieomgeving van een PromptManager-loop (stack compose). PromptManager roept het
# aan als `timeout 1800 sh .promptmanager/acceptance-start.sh <naam>` met de worktreeroot
# als werkmap en een minimale omgeving (PATH, HOME, DOCKER_HOST en eventueel
# PROMPTMANAGER_TASK_PATH, de opdrachtmap .ai/features/<x> of .ai/bugfix/<x>), nadat
# compose-setup.sh de .env met COMPOSE_PROJECT_NAME=<naam> heeft gemaakt.
# Contract: docs/techdoc/worktree-details.md (compose runner) in PromptManager.
#
# De hook bouwt en start de omgeving. Met een live-regel controleert hij het script
# en het project vooraf; de proefagent voert de hele regel later uit. Zonder live-regel
# vult aimm seed de omgeving aan met fictieve testdata.
# De laatste regel van de uitvoer is bij exit 0
#   ACCEPTANCE_URL=http://<AIMM_HOSTNAME>:<AIMM_WEB_PORT>
# De omgeving krijgt geen geheimen van aimm-dev,
# behalve de EODHD-sleutel, de Claude-login en het contactadres AIMM_CONTACT van de
# webbron (compose-setup.sh); de api leest dat adres uit de .env, de hook toont het nooit.
# Weigert altijd in de hoofdmap: daar draait aimm-dev.
#
# Exit: 0 gestart, 1 omgevingsfout of weigering, 2 ongeldige aanroep.
set -eu

usage() {
    echo "Gebruik: sh .promptmanager/acceptance-start.sh <naam>   (Compose-projectnaam: a-z, 0-9, _ en -)" >&2
    exit 2
}

[ $# -eq 1 ] || usage
name=$1
case $name in
    '' | *[!a-z0-9_-]* | [_-]*) usage ;;
esac

root=$(git rev-parse --show-toplevel)
cd "$root"
git_dir=$(git rev-parse --path-format=absolute --git-dir)
common_dir=$(git rev-parse --path-format=absolute --git-common-dir)
if [ "$git_dir" = "$common_dir" ]; then
    echo "Geweigerd: $root is de hoofdmap (daar draait aimm-dev), geen gekoppelde worktree." >&2
    exit 1
fi

value() { sed -n "s/^$1=//p" .env | tail -n 1; }

if [ ! -f .env ]; then
    echo "Geen .env in $root; draai eerst .promptmanager/compose-setup.sh $name." >&2
    exit 1
fi
if [ "$(value COMPOSE_PROJECT_NAME)" != "$name" ]; then
    echo ".env hoort bij project '$(value COMPOSE_PROJECT_NAME)', niet bij '$name'." >&2
    exit 1
fi
host=$(value AIMM_HOSTNAME)
port=$(value AIMM_WEB_PORT)
if [ "$host" != "$name.localhost" ] || [ -z "$port" ]; then
    echo ".env heeft geen AIMM_HOSTNAME $name.localhost of geen AIMM_WEB_PORT." >&2
    exit 1
fi

refuse() {
    echo "Geweigerd: $*" >&2
    exit 1
}

# De voorbereidingsregel van de opdracht, vóór elke Docker-actie.
task_file=
section=
case ${PROMPTMANAGER_TASK_PATH:-} in
    .ai/features/?*) task_file=$PROMPTMANAGER_TASK_PATH/spec.md section='Acceptatietest eigenaar' ;;
    .ai/bugfix/?*) task_file=$PROMPTMANAGER_TASK_PATH/report.md section='Acceptatie' ;;
esac
script=
if [ -n "$task_file" ] && [ -f "$task_file" ]; then
    # Herken alleen het begin van de live-regel, ook met extra argumenten.
    command=$(awk -v kop="$section" '
        /^#+[[:space:]]/ { kop_regel = $0; sub(/^#+[[:space:]]+/, "", kop_regel); sub(/[[:space:]]+$/, "", kop_regel); binnen = (kop_regel == kop); next }
        binnen { print }
    ' "$task_file" | grep -Eo '`sh scripts/verify-[a-z0-9-]+-live\.sh --acceptatie' | head -n 1 | sed 's/^`//')
    if [ -n "$command" ]; then
        script=${command#sh }
        script=${script% --acceptatie}
        [ -f "$script" ] || refuse "$script uit $task_file bestaat niet"
    fi
fi

# Vóór elke Compose-actie: een vreemd project zou Compose anders kunnen vervangen.
if [ -n "$script" ]; then
    fail() { refuse "$*"; }
    # shellcheck source=scripts/acceptatie-project.sh
    . scripts/acceptatie-project.sh
    acceptatie_project nieuw
fi

docker compose build db api web
docker compose up -d --wait db
docker compose run --rm migrate
if [ -z "$script" ]; then
    docker compose run --rm api aimm seed
fi
docker compose up -d --wait api web

echo "ACCEPTANCE_URL=http://$host:$port"
