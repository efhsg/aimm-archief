#!/bin/sh
# Live-proef met EODHD en SEC, via dezelfde routes als Bedrijfsdata in het dossier.
# Gebruik: sh scripts/verify-aandelenstand-gebroken-boekjaar-live.sh [--acceptatie]
set -eu
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-aandelenstand-gebroken-boekjaar-live.sh [--acceptatie]' >&2; exit 2 ;;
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

verify_name=verify-aandelenstand-gebroken-boekjaar-live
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

def call(method, path="", body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(root + path, headers=headers, data=data, method=method)
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)

def import_and_snapshot(name, company, isin, ticker):
    security = call("POST", body={
        "company_name": company, "name": name, "isin": isin, "share_class": "Gewoon",
        "listings": [{"exchange": "XNAS", "symbol": ticker, "currency": "USD", "quote_unit": "1",
                      "provider_identifiers": [{"provider": "eodhd", "code": ticker + ".US",
                                                "valid_from": "2020-01-01"}]}],
    })
    base = "/" + security["id"]
    print(name, security["id"], flush=True)
    for dataset in ("eod", "div", "splits", "fundamentals"):
        status = call("POST", base + "/imports/eodhd/" + dataset)
        assert status["last_success"] and not status["last_failure"], (name, dataset, status)
    imported = call("POST", base + "/imports/sec")
    record = (imported["status"] or {}).get("last_success")
    assert imported["message"] is None and record and record["request_count"] == 1, (name, imported)
    confirmation = call("GET", base + "/confirmation")
    snapshot = call("POST", base + "/snapshots", {"reference_date": "2026-12-01"})
    return confirmation, snapshot

def check_shares(dossier, end, amount, provider, accession=None):
    confirmation, snapshot = dossier
    def shares(rows):
        (row,) = [row for row in rows
                  if row["concept"] == "aandelen_uitstaand" and row["on_date"] == end]
        return row

    confirmed = shares(confirmation["rows"])
    assert confirmed["usable"], confirmed
    (value,) = confirmed["values"]
    taken = shares(snapshot["values"])
    (source,) = taken["sources"]
    assert source["source"] == value["source"] == provider, (source, value)
    path = source["source_path"]
    assert path == value["source_path"], (source, value)
    if provider == "eodhd":
        assert source["on_date"] == end, source
        assert path.startswith("outstandingShares.quarterly.") and path.endswith(".shares"), source
    else:
        assert path == f"10-K {accession} · us-gaap:CommonStockSharesOutstanding · {end}", source
    for row in (value, taken):
        assert (Decimal(row["value"]), row["unit"], row["currency"]) == (amount, "aantal", None), row
    print(end, amount, path, flush=True)

apple = import_and_snapshot("Apple", "Apple Inc.", "US0378331005", "AAPL")
check_shares(apple, "2025-09-30", 15_004_697_000, "eodhd")
nvidia = import_and_snapshot("Nvidia", "NVIDIA Corporation", "US67066G1040", "NVDA")
check_shares(nvidia, "2026-01-25", 24_304_000_000, "sec", "0001045810-26-000021")
check_shares(nvidia, "2024-01-28", 2_464_000_000, "sec", "0001045810-24-000029")
'

source_commit start
begin "Database en API van de proef"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api
if ! dc exec -T api sh -c 'test -n "${AIMM_CONTACT:-}"' >/dev/null 2>&1; then
    fail "AIMM_CONTACT ontbreekt in de API."
fi
begin "Apple en Nvidia importeren en de aandelenstand in bevestiging en snapshot controleren"
must dc exec -T api python -c "$api_code"
apple=$(sed -n 's/^Apple \([0-9a-f-]*\)$/\1/p' "$out")
nvidia=$(sed -n 's/^Nvidia \([0-9a-f-]*\)$/\1/p' "$out")
[ -n "$apple" ] && [ -n "$nvidia" ] || fail "Apple- of Nvidia-ID ontbreekt"
if [ -n "$acceptatie" ]; then
    must dc up -d --wait web
    say "Apple: $origin/aandelen/$apple#bevestiging"
    say "Nvidia: $origin/aandelen/$nvidia#bevestiging"
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD: aandelenstanden voor Apple en Nvidia, met vindplaats en tolerantie 0"
