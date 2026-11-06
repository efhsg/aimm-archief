#!/bin/sh
# CLI-importproef F2.1 A1-F1 in een eigen wegwerpproject, nooit aimm-dev of de echte
# leverancier. Met een sleutel en zonder EODHD_BASE_URL zet docker/eodhd-search.env een lege
# EODHD_BASE_URL in `api`; het README-commando `aimm import eodhd` moet die als standaard-URL
# lezen in plaats van met exit 2 te weigeren. Gebruikt scripts/verify-lib.sh ongewijzigd.
# Vanuit de worktree-root, met een schone, gecommitte werkboom:
#   sh -c '. .ai/features/.archive/f2-1-zoeken/implementation/cli-proof.sh' scripts/cli-proof
# Log: artifacts/cli-proof-f2.1-zoeken-<UTC>.log
set -u
verify_name=cli-proof-f2.1-zoeken
. "$(dirname "$0")/verify-lib.sh"

# Synthetische sleutel voor de nepleverancier; alleen via de omgeving, nooit in het log.
fake_key=synthetisch-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')
FAKE_EODHD_KEY=$fake_key
FAKE_EODHD_SCRIPT=$(cat "$root/scripts/eodhd-fake.mjs")
export FAKE_EODHD_KEY FAKE_EODHD_SCRIPT

requests() {
    docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__count').then((r) => r.text()).then(console.log)" 2>&1 |
        sed -n 's/.*"requests":\([0-9]*\).*/\1/p'
}

source_commit start

begin "Wegwerpproject, images, migratie, stack en nepleverancier"
create_project
fake_container="$project-eodhd"
must dc --profile tools build db api web e2e
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api web
say "\$ api /api/v1/securities --method POST (effect met eodhd-identifier VRZN.AS)"
{ dc run --rm -T --no-deps -e AIMM_KEY e2e node --input-type=module - "$web/api/v1/securities" --auth bearer \
    --method POST --json '{"company_name":"Verzonnen Voorbeeld N.V.","name":"Verzonnen Voorbeeld","isin":"NL000VRZN004","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"VRZN","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"eodhd","code":"VRZN.AS","valid_from":"2026-01-01"}]}]}' \
    <"$root/scripts/http-check.mjs" 2>&1; } | tee "$out" | stamp
expect "HTTP 201"
security_id=$(sed -n 's/^{"id":"\([0-9a-f-]\{36\}\)".*/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"
must dc run -d --no-deps --name "$fake_container" -e FAKE_EODHD_KEY -e FAKE_EODHD_SCRIPT e2e \
    sh -c 'exec node --input-type=module -e "$FAKE_EODHD_SCRIPT"'
deadline=$(($(date +%s) + 30))
until docker exec "$fake_container" node -e "fetch('http://127.0.0.1:8080/__count').then(() => process.exit(0), () => process.exit(1))" 2>/dev/null; do
    [ "$(date +%s)" -lt "$deadline" ] || fail "nepleverancier start niet"
    sleep 1
done

begin "1. Sleutel zonder EODHD_BASE_URL: lege basis-URL in api leest als standaard"
EODHD_API_KEY=$fake_key
export EODHD_API_KEY
must dc up -d --wait api
docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$(container api)" | grep -c '^EODHD_BASE_URL=$' >"$out"
say "Lege EODHD_BASE_URL-regels in api: $(cat "$out")"
[ "$(cat "$out")" = 1 ] || fail "api hoort een lege EODHD_BASE_URL te hebben (docker/eodhd-search.env)"
must dc run --rm -T -e EODHD_API_KEY api python -c 'from aimm.application.config import load_eodhd_settings as s; print("base_url", s().base_url)'
expect "base_url https://eodhd.com/api"
# README-commando; HTTPS_PROXY naar een gesloten lokale poort houdt elk request binnen de
# container, zodat EODHD nooit wordt bereikt. Verwacht: voorbij de configuratie (geen exit 2),
# een mislukte levering (exit 1).
run dc run --rm -T -e EODHD_API_KEY -e HTTPS_PROXY=http://127.0.0.1:9 api aimm import eodhd "$security_id" --dataset eod
[ "$rc" -eq 1 ] || fail "verwacht exit 1 (geblokkeerd netwerk), kreeg $rc"
expect_not "Ongeldige configuratie"
expect "Import eod VRZN.AS"
[ "$(requests)" = 0 ] || fail "nepleverancier hoort nog geen request te hebben"

begin "2. Zelfde README-pad met de nepleverancier als expliciete basis-URL: gepubliceerd"
EODHD_BASE_URL="http://$fake_container:8080/api"
export EODHD_BASE_URL
must dc run --rm -T -e EODHD_API_KEY -e EODHD_BASE_URL api aimm import eodhd "$security_id" --dataset eod
expect "Import eod VRZN.AS: gepubliceerd"
[ "$(requests)" = 1 ] || fail "verwacht 1 leveranciersrequest, geteld: $(requests)"
say "Leveranciersrequests: 1"

begin "3. Zonder sleutel weigert de CLI nog steeds"
unset EODHD_API_KEY EODHD_BASE_URL
run dc run --rm -T api aimm import eodhd "$security_id" --dataset eod
[ "$rc" -eq 2 ] || fail "import zonder sleutel moet weigeren met exit 2"
expect "EODHD_API_KEY"

begin "Sleutel nergens in logs"
dc logs --no-color api web db >"$out" 2>&1
docker logs "$fake_container" >>"$out" 2>&1
grep -qF -- "$fake_key" "$out" && fail "de sleutel staat in een containerlog"
grep -qF -- "$fake_key" "$log" && fail "de sleutel staat in het proeflog"
say "Geen sleutel in de logs"

source_commit end
say 'F2.1 CLI-IMPORTPROEF GESLAAGD'
