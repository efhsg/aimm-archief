#!/bin/sh
# Acceptatieomgeving van een PromptManager-loop (stack compose). PromptManager roept het
# aan als `timeout 1800 sh .promptmanager/acceptance-start.sh <naam>` met de worktreeroot
# als werkmap en een minimale omgeving (PATH, HOME en DOCKER_HOST), nadat
# compose-setup.sh de .env met COMPOSE_PROJECT_NAME=<naam> heeft gemaakt.
# Contract: docs/techdoc/worktree-details.md (compose runner) in PromptManager.
#
# De hook bouwt en start de omgeving en vult haar met fictieve testdata (aimm seed).
# De laatste regel van de uitvoer is bij exit 0
#   ACCEPTANCE_URL=http://<AIMM_HOSTNAME>:<AIMM_WEB_PORT>
# De omgeving krijgt geen geheimen van aimm-dev,
# behalve de EODHD-sleutel en het contactadres AIMM_CONTACT van de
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
# De werkinstantie van de hoofdmap nooit herstarten of seeden, ook niet met een gekopieerde .env.
main_project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' "$(dirname "$common_dir")/.env" 2>/dev/null | tail -n 1)
case $name in
    aimm-dev | "${main_project:-aimm-dev}")
        echo "Geweigerd: project $name is de werkinstantie van de hoofdmap." >&2
        exit 1
        ;;
esac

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

docker compose build db api web
docker compose up -d --wait db
docker compose run --rm migrate
docker compose run --rm api aimm seed
docker compose up -d --wait api web

echo "ACCEPTANCE_URL=http://$host:$port"
