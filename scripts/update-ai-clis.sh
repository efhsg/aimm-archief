#!/bin/sh
# Werkt de CLI's van Codex en Claude Code in de backendimage bij naar de nieuwste release
# (ai-providers, keuze 4). Schrijft AIMM_AI_CLI_REFRESH met het huidige tijdstip in de .env
# van deze map (een bestaande regel wordt vervangen), zodat de build de laag met de CLI's
# opnieuw bouwt en een latere deploy dezelfde laag gebruikt. Daarna draait het
# scripts/deploy.sh (back-up, build, migratie, start) en toont het de versie van beide CLI's
# in de draaiende api. Een versie in .env (AIMM_CODEX_VERSION, AIMM_CLAUDE_VERSION) blijft
# vastgezet.
#
# Eerst `deploy.sh --check`: weigert dat (bijvoorbeeld in een worktree), dan blijft .env
# ongewijzigd. Voor aimm-dev met DOCKER_HOST naar de agent-Engine, zoals bij de deploy.
#
# Gebruik vanuit de hoofdmap: sh scripts/update-ai-clis.sh
set -eu
[ $# -eq 0 ] || { echo 'Gebruik: sh scripts/update-ai-clis.sh' >&2; exit 2; }
cd "$(dirname "$0")/.."

# Alleen de .env van deze map bepaalt de Compose-variabelen (zoals in deploy.sh).
unset COMPOSE_PROJECT_NAME COMPOSE_FILE COMPOSE_PROFILES COMPOSE_ENV_FILES \
    AIMM_AI_CLI_REFRESH AIMM_CODEX_VERSION AIMM_CLAUDE_VERSION \
    AIMM_AI_PROVIDER AIMM_CLAUDE_MODEL CLAUDE_CODE_OAUTH_TOKEN

[ -f .env ] || { echo "Geweigerd: geen .env in $(pwd)." >&2; exit 2; }
sh scripts/deploy.sh --check

refresh=$(date -u +%Y%m%dT%H%M%SZ)
next=.env.update-ai-clis
rm -f "$next"
(
    umask 077
    set -C
    grep -v '^AIMM_AI_CLI_REFRESH=' .env >"$next" || true
)
# Een laatste regel zonder regeleinde zou met de nieuwe regel versmelten.
[ ! -s "$next" ] || [ -z "$(tail -c 1 "$next")" ] || echo >>"$next"
printf 'AIMM_AI_CLI_REFRESH=%s\n' "$refresh" >>"$next"
mv "$next" .env
echo "AIMM_AI_CLI_REFRESH=$refresh staat in .env."

sh scripts/deploy.sh
echo "CLI-versies in de api:"
# Elke CLI draait met een vaste, minimale omgeving: alleen PATH en een lege tijdelijke HOME,
# zonder DATABASE_URL, AIMM_API_KEY, EODHD-sleutel of Claude-token uit de omgeving van de
# dienst api (beschermde invariant). `--version` heeft geen login nodig.
for cli in codex claude; do
    docker compose exec -T api sh -c \
        'home=$(mktemp -d) && env -i PATH=/usr/local/bin:/usr/bin:/bin HOME="$home" "$1" --version; rc=$?; rm -rf "$home"; exit $rc' \
        sh "$cli"
done
