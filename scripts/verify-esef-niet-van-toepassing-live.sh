#!/bin/sh
# Gebruik: sh scripts/verify-esef-niet-van-toepassing-live.sh [--acceptatie]
set -eu
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-esef-niet-van-toepassing-live.sh [--acceptatie]' >&2; exit 2 ;;
esac
worktree_env=$(dirname "$0")/../.env
contact=${AIMM_CONTACT:-}
eodhd_key=${EODHD_API_KEY:-}
if [ -n "$acceptatie" ]; then
    if [ -z "$contact" ]; then
        unset AIMM_CONTACT
        contact=$(sed -n 's/^AIMM_CONTACT=//p' "$worktree_env" 2>/dev/null | tail -n 1)
    fi
    [ -n "$eodhd_key" ] || eodhd_key=$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" 2>/dev/null | tail -n 1)
fi
case "$contact" in
    ""|'""'|"''") echo 'AIMM_CONTACT ontbreekt.' >&2; exit 2 ;;
esac
[ -n "$eodhd_key" ] || { echo 'EODHD_API_KEY ontbreekt.' >&2; exit 2; }

verify_name=verify-esef-niet-van-toepassing-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
export EODHD_API_KEY

api_code='
import json
import os
import urllib.request

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"], "Content-Type": "application/json"}

def call(method, path="", body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(root + path, headers=headers, data=data, method=method)
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)

security = call("POST", body={
    "company_name": "Apple Inc.", "name": "Apple", "isin": "US0378331005", "share_class": "Gewoon",
    "listings": [{"exchange": "XNAS", "symbol": "AAPL", "currency": "USD", "quote_unit": "1",
                  "provider_identifiers": [{"provider": "eodhd", "code": "AAPL.US",
                                            "valid_from": "2020-01-01"}]}],
})
base = "/" + security["id"]
outcome = call("POST", base + "/reporting-identity/establish")
assert outcome["status"] == "without_esef" and outcome["security"]["without_esef_on"], outcome
for dataset in ("eod", "div", "splits", "fundamentals"):
    status = call("POST", base + "/imports/eodhd/" + dataset)
    assert status["last_success"] and not status["last_failure"], (dataset, status)
imported = call("POST", base + "/imports/sec")
assert imported["message"] is None and (imported["status"] or {}).get("last_success"), imported
print("Apple", security["id"], flush=True)
'

source_commit start
begin "Database en API van de proef"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "Apple zonder ESEF importeren"
must dc exec -T api python -c "$api_code"
apple=$(sed -n 's/^Apple \([0-9a-f-]*\)$/\1/p' "$out")
[ -n "$apple" ] || fail "Apple-ID ontbreekt"
if [ -n "$acceptatie" ]; then
    must dc up -d --wait web
    say "Open Apple in Overzicht: $origin/aandelen/$apple"
    say "Rapportage-identiteit staat op ‘klaar’. Zonder punten is er geen kaart Te doen. Activiteit toont de laatste taak met tijdstip."
    say "Open Apple in Bedrijfsdata: $origin/aandelen/$apple#bedrijfsdata"
    say "ESEF staat op ‘niet van toepassing’ zonder knop. De statusregel noemt ESEF niet."
    say "Open Bevestiging: $origin/aandelen/$apple#bevestiging"
    say "De melding ‘Geen ESEF-identifier’ ontbreekt."
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD: Apple (AAPL.US) is zonder ESEF geïmporteerd"
