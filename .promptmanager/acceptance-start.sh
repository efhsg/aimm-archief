#!/bin/sh
# Acceptatieomgeving van een PromptManager-loop (stack compose). PromptManager roept het
# aan als `sh .promptmanager/acceptance-start.sh <naam>` met de worktreeroot als werkmap
# en een minimale omgeving (PATH, HOME, DOCKER_HOST), nadat compose-setup.sh de .env
# met COMPOSE_PROJECT_NAME=<naam> heeft gemaakt.
# Contract: docs/techdoc/worktree-details.md (compose runner) in PromptManager.
#
# Het script bouwt de images, start db, migreert, seedt fictieve testdata en start api
# en web met --wait. De dienst backup start het niet. De laatste regel van de uitvoer is
#   ACCEPTANCE_URL=http://<AIMM_HOSTNAME>:<AIMM_WEB_PORT>
# PromptManager bewaart alleen die regel. Opnieuw draaien bouwt opnieuw en laat bestaande
# data staan; de seed is herhaalbaar. De omgeving krijgt geen geheimen van aimm-dev,
# behalve de EODHD-sleutel (compose-setup.sh): de .env van de worktree heeft verder eigen
# geheimen (docker/setup-env.sh).
# Weigert altijd in de hoofdmap: daar draait aimm-dev.
#
# Exit: 0 geslaagd, 1 geweigerd of mislukt, 2 ongeldige aanroep.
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

docker compose build db api web
docker compose up -d --wait db
docker compose run --rm migrate
# Dit dossier heeft twee varianten nodig in de applicatiedatabase.
case $(git branch --show-current) in
    delivery/run-*-variant-liquiditeit)
        docker compose run --rm -T api python -c "$(cat scripts/verify-variant-liquiditeit-live.py)" \
            --acceptatie < backend/tests/fixtures/analytics-aannamebestand.json
        ;;
    *) docker compose run --rm api aimm seed ;;
esac
docker compose up -d --wait api web

echo "ACCEPTANCE_URL=http://$host:$port"
