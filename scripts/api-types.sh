#!/bin/sh
# OpenAPI-export, TypeScript-typen en begripsnamen (laag 1; in de runner en in CI).
#
#   sh scripts/api-types.sh          genereert frontend/src/generated/ opnieuw
#   sh scripts/api-types.sh --check  driftcontrole: genereert naar een tijdelijke map en
#                                    vergelijkt; ook ontbrekende of extra bestanden
#                                    falen (exit 1). Wijzigt geen werkbestanden.
#
# Vereist de omgevingen uit `uv sync --locked` en `pnpm install --frozen-lockfile`.
# De export heeft geen database of sleutel nodig. Bewerk frontend/src/generated/
# nooit met de hand.
set -eu

cd "$(dirname "$0")/.."
root=$(pwd)
target="$root/frontend/src/generated"

case ${1:-} in
    "") mode=generate ;;
    --check) mode=check ;;
    *)
        echo "Gebruik: sh scripts/api-types.sh [--check]" >&2
        exit 2
        ;;
esac

# Tijdelijke map in de worktree (artifacts/ is genegeerd); /tmp is in de runner noexec.
mkdir -p "$root/artifacts"
work=$(mktemp -d "$root/artifacts/.api-types.XXXXXX")
trap 'rm -rf "$work"' EXIT
mkdir "$work/generated"

(cd "$root/backend" && uv run --locked aimm openapi) >"$work/generated/openapi.json"
(cd "$root/backend" && uv run --locked aimm begrippen) >"$work/generated/begrippen.json"
(cd "$root/frontend" && pnpm exec openapi-typescript "$work/generated/openapi.json" \
    --output "$work/generated/api.ts")

if [ "$mode" = check ]; then
    if diff -r "$target" "$work/generated"; then
        echo "API-typen en begripsnamen actueel: $target"
        exit 0
    fi
    echo "Drift: frontend/src/generated/ wijkt af van de API-typen of begripsnamen." >&2
    echo "Genereer opnieuw met: sh scripts/api-types.sh" >&2
    exit 1
fi

rm -rf "$target"
cp -R "$work/generated" "$target"
echo "Gegenereerd: frontend/src/generated/ (openapi.json, api.ts, begrippen.json)"
