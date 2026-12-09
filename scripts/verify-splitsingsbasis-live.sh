#!/bin/sh
# Gebruik: sh scripts/verify-splitsingsbasis-live.sh [--acceptatie]
set -eu
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-splitsingsbasis-live.sh [--acceptatie]' >&2; exit 2 ;;
esac
worktree_env=$(dirname "$0")/../.env
eodhd_key=${EODHD_API_KEY:-$(sed -n 's/^EODHD_API_KEY=//p' "$worktree_env" | tail -n 1)}
[ -n "$eodhd_key" ] || { echo 'EODHD_API_KEY ontbreekt.' >&2; exit 2; }

verify_name=verify-splitsingsbasis-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
export EODHD_API_KEY

api_code='
import json
import os
import urllib.request
from decimal import Decimal

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"], "Content-Type": "application/json"}

def call(path="", body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(root + path, headers=headers, data=data)
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)

security = call(body={
    "company_name": "Alphabet Inc.", "name": "GOOGL", "isin": "US02079K3059",
    "share_class": "Klasse A",
    "listings": [{"exchange": "XNAS", "symbol": "GOOGL", "currency": "USD", "quote_unit": "1",
                  "provider_identifiers": [{"provider": "eodhd", "code": "GOOGL.US",
                                            "valid_from": "2020-01-01"}]}],
})
base = "/" + security["id"]
print("GOOGL", security["id"], flush=True)
for dataset in ("eod", "splits"):
    status = call(base + "/imports/eodhd/" + dataset, {})
    assert status["last_success"] and not status["last_failure"], (dataset, status)
listing = security["listings"][0]["id"]
summary = call(base + "/listings/" + listing + "/market-summary")
(close,) = [row for row in summary["prices"]["closes"] if row["trade_date"] == "2022-07-13"]
assert abs(Decimal(close["close"]) - Decimal("111.35")) <= Decimal("0.01"), close
print("GOOGL.US 2022-07-13:", close["close"], "USD", flush=True)
'

source_commit start
begin "Database en API van de proef"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api
begin "GOOGL toevoegen en de koerslijn op de splitsingsbasis controleren"
must dc exec -T api python -c "$api_code"
if [ -n "$acceptatie" ]; then
    security_id=$(sed -n 's/^GOOGL \([0-9a-f-]\{36\}\)$/\1/p' "$out")
    [ -n "$security_id" ] || fail "GOOGL-ID ontbreekt"
    must dc up -d --wait web
    say "GOOGL: $origin/aandelen/$security_id"
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD: GOOGL-koers op 13 juli 2022 binnen 0,01 USD van 111,35"
