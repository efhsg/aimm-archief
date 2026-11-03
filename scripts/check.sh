#!/bin/sh
# Laag 1 in één commando: dependencies uit de lockfiles, formatting, lint, typen,
# importgrenzen, unit-tests zonder database, de driftcontrole van de API-typen en de
# volledigheid van de koppeling tussen paden en verify-scripts.
# Dit script is de bron voor laag 1; AGENTS.md en CI verwijzen ernaar. Wijzigt geen
# code of lockfiles. Gebruik vanuit de repository-root: sh scripts/check.sh
set -eu

cd "$(dirname "$0")/.."

echo "== Verify-koppeling"
sh scripts/verify-select.sh --check

echo "== Backend"
(
    cd backend
    uv sync --locked
    uv run --locked ruff format --check .
    uv run --locked ruff check .
    uv run --locked mypy
    uv run --locked lint-imports
    uv run --locked pytest -m "not integration"
)

echo "== Frontend"
(
    cd frontend
    pnpm install --frozen-lockfile
    pnpm exec tsc --noEmit
    pnpm exec eslint .
)

echo "== API-typen"
sh scripts/api-types.sh --check

echo "LAAG 1 GESLAAGD"
