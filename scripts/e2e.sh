#!/bin/sh
# Playwright-smoketest van deze worktree (laag 2): bouwt de e2e-image, draait
# `docker compose run --rm e2e` en verwijdert de image daarna, ook na een afwijking of
# afbreken. Zo bestaat de Playwright-image (±3 GB op de Engine) alleen tijdens de run;
# de lagen blijven in de gedeelde buildcache, zodat een volgende run niet opnieuw
# downloadt of installeert. Vereist een draaiende stack met een geseed aandeel.
# Gebruik vanuit de worktree: sh scripts/e2e.sh
set -u
cd "$(dirname "$0")/.." || exit 1

project=$(docker compose config 2>/dev/null | sed -n 's/^name: //p')
[ -n "$project" ] || { echo "Geen Compose-project; maak eerst .env met sh docker/setup-env.sh" >&2; exit 1; }
image=$project-e2e

cleanup() {
    status=$?
    trap - EXIT
    if docker image inspect "$image" >/dev/null 2>&1; then
        docker image rm "$image" >/dev/null || status=1
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' HUP INT TERM

docker compose run --rm --build e2e
