#!/bin/sh
# Kleine browserproef in een eigen wegwerpproject (scripts/verify-lib.sh), nooit
# aimm-dev: alleen db, api, web en e2e bouwen (met buildcache), migreren, seeden en de
# bestaande Playwright-smoketest (frontend/tests/smoke.spec.ts) eenmaal draaien. Daarna
# de API stoppen: de browser toont "De API is niet bereikbaar" en "Opnieuw proberen",
# zonder kale HTTP 500; na een herstart ontgrendelt de browser en leest de opgeslagen
# naam terug (beide met scripts/browser-state.mjs). Geen laag 1, integratiesuite of
# overige fase-1-proeven: die doet scripts/verify-1b.sh.
# Log en screenshots: artifacts/verify-browser-<UTC>.log en …-<label>.png.
# Gebruik vanuit de repository-root: sh scripts/verify-browser.sh
set -u
[ $# -eq 0 ] || { echo 'Gebruik: sh scripts/verify-browser.sh' >&2; exit 2; }
verify_name=verify-browser
# shellcheck source=scripts/verify-lib.sh
. "$(dirname "$0")/verify-lib.sh"

# Browsercontrole in Chromium (e2e-image, stacknetwerk): verschijnt de tekst in <main>?
# Screenshot naar artifacts/verify-browser-<UTC>-<label>.png. --no-deps: een bewust
# gestopte api blijft gestopt.
browser_state() {
    label=$1
    shift
    shot="$root/artifacts/$verify_name-$started-$label.png"
    say "\$ dc run --rm -T --no-deps e2e node --input-type=module - $* < scripts/browser-state.mjs"
    dc run --rm -T --no-deps e2e node --input-type=module - "$@" \
        <"$root/scripts/browser-state.mjs" >"$out" 2>&1
    rc=$?
    sed -n 's/^PNG //p' "$out" | base64 -d >"$shot" 2>/dev/null
    sed -i '/^PNG /d' "$out"
    stamp <"$out"
    say "  exit $rc; screenshot $shot"
    [ "$rc" -eq 0 ] || fail "browser toont niet: $1"
}

source_commit start

begin "Wegwerpproject en images"
create_project
must dc --profile tools build db api web e2e

begin "Migratie, seed, API en web"
must dc up -d --wait --wait-timeout 120 db
must dc run --rm -T migrate
must dc run --rm -T api aimm seed
must dc up -d --wait --wait-timeout 180 api web

begin "Playwright-smoketest: ontgrendelen, hernoemen (fout en herstel), opnieuw lezen, vergrendelen"
new_name="AIMM Demo-aandeel (hernoemd in de browser)"
E2E_NEW_NAME=$new_name
export E2E_NEW_NAME
must dc run --rm -T --no-deps -e E2E_NEW_NAME e2e
expect "1 passed"
expect "HERNOEMD: $new_name"
say "Smoketest geslaagd"

begin "API onbereikbaar: duidelijke melding in de browser, daarna herstel"
must dc stop api
browser_state onbereikbaar "De API is niet bereikbaar"
expect "Aandelen laden mislukt: De API is niet bereikbaar."
expect "Opnieuw proberen"
expect_not "HTTP 500"
must dc start api
wait_healthy api 60
browser_state herstel "$new_name" --unlock
say "API-faal-/herstelproef geslaagd: melding zonder HTTP 500, na herstel de opgeslagen naam"

source_commit end
say 'BROWSER VERIFICATIE GESLAAGD'
