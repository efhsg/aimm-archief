#!/bin/sh
# Compose-setup van een PromptManager-worktree (stack compose). PromptManager roept het
# aan als `sh .promptmanager/compose-setup.sh <naam>` met de worktreeroot als werkmap,
# controleert daarna dat `docker compose config` die naam geeft en dat er geen
# containers van het project zijn, en ruimt het project bij worktree/remove zelf op.
# Contract: docs/techdoc/worktree-details.md (compose runner) in PromptManager.
#
# Het script zorgt alleen voor een .env met COMPOSE_PROJECT_NAME=<naam>; het start
# niets en schrijft geen geheimen naar de uitvoer. Opnieuw draaien geeft hetzelfde
# resultaat. De worktree krijgt geen geheimen van aimm-dev, behalve de EODHD-sleutel, de
# Claude-login en het contactadres: de laatste niet-lege EODHD_API_KEY,
# CLAUDE_CODE_OAUTH_TOKEN en AIMM_CONTACT uit de .env van de hoofdmap komen elk als één
# regel in de .env, tenzij daar al een niet-lege
# staat. Zonder waarde in de hoofdmap komt er niets bij. docker/setup-env.sh blijft de enige generator van env-bestanden:
# - geen .env: een nieuwe met deze naam;
# - .env met deze naam: alleen ontbrekende waarden aanvullen;
# - .env met een andere naam (bijvoorbeeld gekopieerd van de hoofdmap): hernoemen naar
#   .env.voor-compose-setup en een nieuwe maken. Bestaat die al, dan stopt het script
#   zonder iets te wijzigen.
# Weigert altijd in de hoofdmap: daar draait aimm-dev.
#
# Exit: 0 geslaagd, 1 geweigerd of mislukt, 2 ongeldige aanroep.
set -eu

usage() {
    echo "Gebruik: sh .promptmanager/compose-setup.sh <naam>   (Compose-projectnaam: a-z, 0-9, _ en -)" >&2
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

env_name() { sed -n 's/^COMPOSE_PROJECT_NAME=//p' .env | tail -n 1; }

if [ -e .env ] || [ -L .env ]; then
    current=$(env_name)
    if [ "$current" = "$name" ]; then
        sh docker/setup-env.sh
    else
        backup=.env.voor-compose-setup
        if [ -e "$backup" ] || [ -L "$backup" ]; then
            echo ".env heeft project '${current:-geen}' in plaats van '$name', en $backup bestaat al." >&2
            echo "Niets gewijzigd; verplaats of verwijder een van beide zelf." >&2
            exit 1
        fi
        mv .env "$backup"
        echo ".env had project '${current:-geen}'; hernoemd naar $backup."
        sh docker/setup-env.sh --project "$name"
    fi
else
    sh docker/setup-env.sh --project "$name"
fi

configured=$(env_name)
if [ "$configured" != "$name" ]; then
    echo ".env heeft na de setup project '${configured:-geen}' in plaats van '$name'." >&2
    exit 1
fi

# Alleen deze drie waarden uit de .env van de hoofdmap; ze komen nooit in de uitvoer.
main_value() { sed -n "s/^$1=\(..*\)\$/\1/p" "$2" 2>/dev/null | tail -n 1; }
main_env="$(dirname "$common_dir")/.env"
copy_from_main() {
    if [ -n "$(main_value "$1" .env)" ]; then
        echo "$2 stond al in .env."
        return
    fi
    value=
    [ ! -f "$main_env" ] || [ ! -r "$main_env" ] || value=$(main_value "$1" "$main_env")
    if [ -n "$value" ]; then
        # Een laatste regel zonder regeleinde zou met de nieuwe regel versmelten.
        [ -z "$(tail -c 1 .env)" ] || echo >>.env
        printf '%s=%s\n' "$1" "$value" >>.env
        echo "$2 overgenomen uit de hoofdmap."
    else
        echo "Geen $2 in de hoofdmap; $3"
    fi
}
copy_from_main EODHD_API_KEY EODHD-sleutel "zoeken en importeren werken hier niet."
copy_from_main CLAUDE_CODE_OAUTH_TOKEN Claude-login "cijfers lezen met Claude werkt hier niet."
copy_from_main AIMM_CONTACT Contactadres "sec.gov weigert hier documenten."
echo "Compose-setup geslaagd: project $name."
