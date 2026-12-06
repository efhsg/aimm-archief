#!/bin/sh
# Invoerbehoud in de browser (besluit 16 november 2026, .claude/rules/testing.md): de enige
# browserproef. Onopgeslagen notitietekst overleeft een 401 en het opnieuw ontgrendelen, en
# een open blok in Bevestiging houdt zijn invoer bij een mislukte herlezing en bij "Opnieuw
# proberen". Draait scripts/invoerbehoud.mjs in de e2e-image tegen de web-image van deze
# bron, in een eigen wegwerpproject (scripts/verify-lib.sh), nooit aimm-dev. Nieuw aandeel
# houdt handmatige invoer bij een zoekfout en verstuurt alleen de gekozen notering.
# Inrichten stelt de identiteit vast en importeert de bronnen die bij de uitkomst horen.
# De API is nagebootst in de browser; db en api starten daarom niet.
# Log en bij een afwijking een screenshot: artifacts/verify-invoerbehoud-<UTC>.log en .png.
# Gebruik vanuit de repository-root: sh scripts/verify-invoerbehoud.sh
set -u
[ $# -eq 0 ] || { echo 'Gebruik: sh scripts/verify-invoerbehoud.sh' >&2; exit 2; }
verify_name=verify-invoerbehoud
# shellcheck source=scripts/verify-lib.sh
. "$(dirname "$0")/verify-lib.sh"

source_commit start

begin "Wegwerpproject en images"
create_project
must dc --profile tools build web e2e

begin "Web zonder API"
must dc up -d --no-deps --wait --wait-timeout 120 web

begin "Invoerbehoud bij vergrendelen en een mislukte herlezing"
say "\$ dc run --rm -T --no-deps e2e node --input-type=module - < scripts/invoerbehoud.mjs"
{ dc run --rm -T --no-deps e2e node --input-type=module - \
    <"$root/scripts/invoerbehoud.mjs" 2>&1; echo $? >"$rc_file"; } >"$out"
rc=$(cat "$rc_file")
shot="$root/artifacts/$verify_name-$started.png"
sed -n 's/^PNG //p' "$out" | base64 -d >"$shot" 2>/dev/null
[ -s "$shot" ] || rm -f "$shot"
sed -i '/^PNG /d' "$out"
stamp <"$out"
say "  exit $rc"
[ "$rc" -eq 0 ] || fail "invoerbehoud mislukt; screenshot $shot"

source_commit end
say 'INVOERBEHOUD VERIFICATIE GESLAAGD'
