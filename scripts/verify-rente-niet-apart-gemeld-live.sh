#!/bin/sh
# Gebruik: sh scripts/verify-rente-niet-apart-gemeld-live.sh [--acceptatie]
set -eu
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-rente-niet-apart-gemeld-live.sh [--acceptatie]' >&2; exit 2 ;;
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

verify_name=verify-rente-niet-apart-gemeld-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
export EODHD_API_KEY

api_code='
import json
import os
import urllib.request
from uuid import UUID

from aimm.analytics.basislijn import basislijn
from aimm.application.bootstrap import Runtime
from aimm.application.config import load_settings
from aimm.application.use_cases import snapshot_invoer

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"], "Content-Type": "application/json"}

def call(method, path="", body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(root + path, headers=headers, data=data, method=method)
    with urllib.request.urlopen(request, timeout=180) as response:
        return None if response.status == 204 else json.load(response)

security = call("POST", body={
    "company_name": "Apple Inc.", "name": "Apple", "isin": "US0378331005", "share_class": "Gewoon",
    "listings": [{"exchange": "XNAS", "symbol": "AAPL", "currency": "USD", "quote_unit": "1",
                  "provider_identifiers": [{"provider": "eodhd", "code": "AAPL.US",
                                            "valid_from": "2020-01-01"}]}],
})
base = "/" + security["id"]
call("POST", base + "/reporting-identity/without-esef")
for dataset in ("eod", "div", "splits", "fundamentals"):
    status = call("POST", base + "/imports/eodhd/" + dataset)
    assert status["last_success"] and not status["last_failure"], (dataset, status)
imported = call("POST", base + "/imports/sec")
assert imported["message"] is None and (imported["status"] or {}).get("last_success"), imported

rows = call("GET", base + "/confirmation")["rows"]
attention = [(r["concept"], r["period_label"], r["attention"]) for r in rows if r["attention"] is not None]
assert not attention, attention
print("Apple heeft geen combinaties die aandacht vragen.", flush=True)

snapshot = call("POST", base + "/snapshots", {"reference_date": "2026-12-01"})
runtime = Runtime(load_settings())
try:
    with runtime.dossier() as dossier:
        bron = dossier.evidence.snapshot(UUID(security["company_id"]), UUID(snapshot["id"]))
        invoer = snapshot_invoer(dossier, bron)
finally:
    runtime.dispose()
post = basislijn(invoer)["overige_nietkas"]
assert "waarde" in post and post["regel"].endswith("ebt = resultaat_voor_belasting"), post
print("overige_nietkas", post, flush=True)

# Laat het dossier klaarstaan bij de stap Snapshot maken.
call("DELETE", base + "/snapshots/" + snapshot["id"])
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

begin "Apple importeren en Bevestiging en de basislijn controleren"
must dc exec -T api python -c "$api_code"
apple=$(sed -n 's/^Apple \([0-9a-f-]*\)$/\1/p' "$out")
[ -n "$apple" ] || fail "Apple-ID ontbreekt"
if [ -n "$acceptatie" ]; then
    must dc up -d --wait web
    say "Open Apple in Overzicht, waar Waarden bevestigen klaar staat: $origin/aandelen/$apple#overzicht"
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD: Apple vraagt geen aandacht en overige_nietkas gebruikt resultaat_voor_belasting"
