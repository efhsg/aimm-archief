#!/bin/sh
# Laag 1 in één commando: dependencies uit de lockfiles, formatting, lint, typen,
# importgrenzen, unit-tests zonder database, de driftcontrole van de API-typen, de
# volledigheid van de koppeling tussen paden en verify-scripts en de controle van de
# shellscripts (syntaxis en ShellCheck).
# Dit script is de bron voor laag 1; AGENTS.md en CI verwijzen ernaar. Wijzigt geen
# code of lockfiles. Gebruik vanuit de repository-root: sh scripts/check.sh [<base>]
# Met een basis (de servercontroles van de lus geven hun laatste groene checkpoint) draait een
# blok alleen als een pad van dat onderdeel sinds die basis veranderde, en kiezen de unit-tests
# ten opzichte van die basis. Zonder basis, of als git de paden niet kan bepalen, draait alles.
set -eu

[ $# -le 1 ] || { echo 'Gebruik: sh scripts/check.sh [<base>]' >&2; exit 2; }
base=${1:-}
cd "$(dirname "$0")/.."

paths=ALLE
if [ -n "$base" ]; then
    paths=$(git diff --name-only "$base"...HEAD && git diff --name-only HEAD && git ls-files --others --exclude-standard) \
        || paths=ALLE
fi
# Of een gewijzigd pad onder het onderdeel valt (uitgebreide regex op het pad).
geraakt() { [ "$paths" = ALLE ] || printf '%s\n' "$paths" | grep -Eq "$1"; }

echo "== Verify-koppeling"
sh scripts/verify-select.sh --check

if geraakt '^(backend/|scripts/(check\.sh|relevante-tests\.py)$)'; then
    echo "== Backend"
    (
        cd backend
        uv sync --locked
        uv run --locked ruff format --check .
        uv run --locked ruff check .
        uv run --locked mypy
        uv run --locked lint-imports
        # Alleen de unit-tests die de wijziging raakt (scripts/relevante-tests.py).
        tests=$(uv run --locked python -I ../scripts/relevante-tests.py unit ${base:+"$base"}) || tests=ALLE
        case $tests in
            ALLE) uv run --locked pytest -m "not integration" -n 4 ;;
            "") echo "Geen relevante unit-tests" ;;
            *) uv run --locked pytest -m "not integration" -n 4 $tests ;;
        esac
    )
else
    echo "== Backend: ongewijzigd sinds $base"
fi

if geraakt '^(frontend/|scripts/check\.sh$)'; then
    echo "== Frontend"
    (
        cd frontend
        pnpm install --frozen-lockfile
        pnpm exec tsc --noEmit
        pnpm exec eslint .
    )
else
    echo "== Frontend: ongewijzigd sinds $base"
fi

if geraakt '^(backend/|frontend/|scripts/(check|api-types)\.sh$)'; then
    echo "== API-typen"
    # De export gebruikt openapi-typescript uit de frontendpakketten; het frontendblok installeerde ze mogelijk al.
    geraakt '^(frontend/|scripts/check\.sh$)' || (cd frontend && pnpm install --frozen-lockfile)
    sh scripts/api-types.sh --check
else
    echo "== API-typen: ongewijzigd sinds $base"
fi

if geraakt '^scripts/.*\.sh$'; then
    echo "== Shellscripts"
    for script in scripts/*.sh; do sh -n "$script"; done
    shellcheck() { uv tool run --from shellcheck-py==0.11.0.1 shellcheck -s sh -x "$@"; }
    shellcheck -S error scripts/*.sh
    # Een nieuw script ook op waarschuwingen; bestaande scripts houden hun stand.
    nieuw=$({ [ -z "$base" ] || git diff --name-only --diff-filter=A "$base"...HEAD -- 'scripts/*.sh'
        git ls-files --others --exclude-standard -- 'scripts/*.sh'; } | sort -u)
    # shellcheck disable=SC2086 # paden onder scripts/ zonder spaties
    [ -z "$nieuw" ] || shellcheck $nieuw
else
    echo "== Shellscripts: ongewijzigd sinds $base"
fi

echo "LAAG 1 GESLAAGD"
