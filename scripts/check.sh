#!/bin/sh
# Laag 1 in één commando: dependencies uit de lockfiles, formatting, lint, typen,
# importgrenzen, unit-tests zonder database en de driftcontrole van de API-typen.
# Dezelfde commando's als in AGENTS.md; CI roept dit script aan. Wijzigt geen code
# of lockfiles. Gebruik vanuit de repository-root: sh scripts/check.sh
set -eu

cd "$(dirname "$0")/.."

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
