#!/bin/sh
# Live-proef met EODHD en SEC, via dezelfde routes als Bedrijfsdata in het dossier.
# Gebruik: sh scripts/verify-sec-feiten-live.sh [--acceptatie]
set -eu
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-sec-feiten-live.sh [--acceptatie]' >&2; exit 2 ;;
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

verify_name=verify-sec-feiten-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$eodhd_key
export EODHD_API_KEY

api_code='
import json
import os
import sys
import urllib.request
from decimal import Decimal

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"], "Content-Type": "application/json"}
reference = "2026-12-01"

def call(method, path="", body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(root + path, headers=headers, data=data, method=method)
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)

def import_company(name, company, isin, ticker, *, without_esef=False):
    security = call("POST", body={
        "company_name": company, "name": name, "isin": isin, "share_class": "Gewoon",
        "listings": [{"exchange": "XNAS", "symbol": ticker, "currency": "USD", "quote_unit": "1",
                      "provider_identifiers": [{"provider": "eodhd", "code": ticker + ".US",
                                                "valid_from": "2020-01-01"}]}],
    })
    base = "/" + security["id"]
    print(name, security["id"], flush=True)
    if without_esef:
        call("POST", base + "/reporting-identity/without-esef")
    for dataset in ("eod", "div", "splits", "fundamentals"):
        status = call("POST", base + "/imports/eodhd/" + dataset)
        assert status["last_success"] and not status["last_failure"], (name, dataset, status)
    imported = call("POST", base + "/imports/sec")
    record = (imported["status"] or {}).get("last_success")
    assert imported["message"] is None and record and record["request_count"] in {1, 2}, (name, imported)
    return base

def import_and_snapshot(name, company, isin, ticker):
    base = import_company(name, company, isin, ticker)
    return base, call("POST", base + "/snapshots", {"reference_date": reference})

def check_values(snapshot, end, accession, expected):
    selected = {}
    for row in snapshot["values"]:
        if (row["period"] or {}).get("end", row["on_date"]) != end:
            continue
        sec = [source for source in row["sources"] if source["source"] == "sec"]
        if not sec:
            continue
        selected[row["concept"]] = Decimal(row["value"])
        if row["concept"] in expected:
            assert row["currency"] == "USD"
            assert all(f"10-K {accession}" in source["source_path"] for source in sec), row
            print(end, row["concept"], row["value"], sec[0]["source_path"], flush=True)
    assert {key: selected.get(key) for key in expected} == expected, selected
    return selected

fiserv, snapshot = import_and_snapshot("Fiserv", "Fiserv, Inc.", "US3377381088", "FISV")
expected = {
    "resultaat_voor_belasting": 4264000000,
    "minderheidsbelangen": 17000000,
    "leasebetalingen": 345000000,
    "voorraden": 0,
    "kortlopende_beleggingen": 0,
    "betaalde_rente_buiten_cfo": 0,
}
check_values(snapshot, "2025-12-31", "0000798354-26-000009", expected)
open_snapshot = [row for row in snapshot["completeness"]
                 if row["obligation"] == "V" and row["status"] != "beschikbaar"]
assert snapshot["outcome"] == "volledig" and not open_snapshot, open_snapshot
confirmation = call("GET", fiserv + "/confirmation")
rows = [row for row in confirmation["rows"] if row["required"] and row["period_label"] == "2025"]
assert rows and all(row["usable"] for row in rows), [row for row in rows if not row["usable"]]
assert {row["concept"] for row in rows if any(v["source"] == "sec" for v in row["values"])} == expected.keys()

minority = next(row for row in confirmation["rows"]
                if row["concept"] == "minderheidsbelangen" and row["on_date"] == "2023-12-31")
(sec,) = [value for value in minority["values"] if value["source"] == "sec"]
# SEC Company Facts, us-gaap:MinorityInterest (USD), vergelijkende balans van 2023.
assert minority["usable"] and sec["currency"] == "USD" and Decimal(sec["value"]) == 651000000, minority
assert sec["source_path"] == "10-K 0000798354-25-000047 · us-gaap:MinorityInterest · 2023-12-31", sec
print("2023-12-31 minderheidsbelangen", sec["value"], sec["source_path"], flush=True)

_, snapshot = import_and_snapshot("Microsoft", "Microsoft Corporation", "US5949181045", "MSFT")
microsoft = check_values(snapshot, "2026-06-30", "0001193125-26-323660",
                         {"resultaat_voor_belasting": 165934000000, "leasebetalingen": 3101000000})
assert microsoft.get("voorraden") != 0, microsoft

if "--acceptatie" in sys.argv:
    googl = import_company("GOOGL", "Alphabet Inc.", "US02079K3059", "GOOGL", without_esef=True)
    rows = call("GET", googl + "/confirmation")["rows"]
    required = [row for row in rows if row["required"] and row["period_label"] == "2025"]
    (minority,) = [row for row in required if row["concept"] == "minderheidsbelangen"]
    (sec,) = [value for value in minority["values"] if value["source"] == "sec"]
    assert minority["on_date"] == "2025-12-31", minority
    assert (Decimal(sec["value"]), sec["currency"]) == (3_400_000_000, "USD"), sec
    assert sec["source_path"] == (
        "10-K 0001652044-26-000018 · us-gaap:NoncontrollingInterestInVariableInterestEntity · 2025-12-31"
    ), sec
    assert all(row["usable"] for row in required), [row for row in required if not row["usable"]]
    attention = [row for row in rows if row["attention"] is not None]
    assert not attention, attention
    assert call("GET", googl + "/snapshots") == []
    print("GOOGL 2025-12-31 minderheidsbelangen", sec["value"], sec["source_path"], flush=True)

    def check_sec_leads(name, base, concept, label, accession, expected):
        """Bugfix eodhd-sec-schuld-en-rentebaten: naast EODHD telt de 10-K, tolerantie 0,5%."""
        rows = call("GET", base + "/confirmation")["rows"]
        (row,) = [r for r in rows if r["concept"] == concept and r["period_label"] == label]
        sec = [v for v in row["values"] if v["source"] == "sec"]
        eodhd = [v for v in row["values"] if v["source"] == "eodhd"]
        assert sec and eodhd and row["usable"], row
        assert row["status"] in ("leidend", "bevestigd") and row["values"][0] == sec[0], row
        value = Decimal(sec[0]["value"])
        assert sec[0]["currency"] == "USD", sec
        assert abs(value - expected) <= Decimal("0.005") * expected, (value, expected)
        assert sec[0]["source_path"].startswith("10-K " + accession), sec
        if any(Decimal(v["value"]) != value for v in eodhd):
            assert "; SEC " in (row["notice"] or ""), row
        print(name, label, concept, value, sec[0]["source_path"], "|", row["notice"], flush=True)

    check_sec_leads("GOOGL", googl, "rentebaten", "2025", "0001652044-26-000018", 4_337_000_000)
    aapl = import_company("AAPL", "Apple Inc.", "US0378331005", "AAPL", without_esef=True)
    check_sec_leads(
        "AAPL", aapl, "bruto_schuld_totaal", "2026", "0000320193-26-000026", 94_479_000_000
    )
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
begin "SEC-feiten importeren en controleren"
must dc exec -T api python -c "$api_code" "$@"
fiserv=$(sed -n 's/^Fiserv \([0-9a-f-]*\)$/\1/p' "$out")
[ -n "$fiserv" ] || fail "Fiserv-ID ontbreekt"
if [ -n "$acceptatie" ]; then
    googl=$(sed -n 's/^GOOGL \([0-9a-f-]*\)$/\1/p' "$out")
    [ -n "$googl" ] || fail "GOOGL-ID ontbreekt"
    aapl=$(sed -n 's/^AAPL \([0-9a-f-]*\)$/\1/p' "$out")
    [ -n "$aapl" ] || fail "AAPL-ID ontbreekt"
    must dc up -d --wait web
    say "Fiserv: $origin/aandelen/$fiserv#bevestiging"
    say "GOOGL: $origin/aandelen/$googl#bevestiging"
    say "AAPL: $origin/aandelen/$aapl#bevestiging"
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD: SEC-feiten voor Fiserv en Microsoft, met vindplaats en tolerantie 0"
