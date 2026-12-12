#!/bin/sh
# Live-proef van kwartaal-uit-sec-10q, alleen op aanvraag of bij de acceptatie, met de code van
# deze werkboom; nooit aimm-dev. Vier betaalde EODHD-requests (fundamentals en slotkoersen van
# LULU.US en ASML.AS) en één SEC-request (Company Facts van CIK 0001397187).
#
# 1. Maakt Lululemon aan (LULU.US), importeert EODHD-fundamentals en -slotkoersen en de
#    SEC-feiten, en maakt een snapshot op peildatum 2026-12-12. Controleert: opening op
#    2026-11-01 met bron sec (10-Q 0001397187-26-000150), bruto schuld 2.177.518.000 USD uit
#    dat 10-Q (±0,5%), 104.013.000 aandelen en TTM-omzet 10.871,4 mln USD (±0,5%; 10-K
#    0001397187-26-000020 en dat 10-Q).
# 2. Maakt ASML aan (ASML.AS), importeert EODHD-fundamentals en -slotkoersen en maakt een
#    snapshot op dezelfde peildatum: de opening blijft op 2026-09-30 uit EODHD.
# Met --acceptatie blijft de omgeving draaien voor de eigenaar: Lululemon → Snapshots.
# Gebruik: sh scripts/verify-kwartaal-uit-sec-10q-live.sh [--acceptatie]
set -eu
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-kwartaal-uit-sec-10q-live.sh [--acceptatie]' >&2; exit 2 ;;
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

verify_name=verify-kwartaal-uit-sec-10q-live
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
day = "2026-12-12"
quarter = "0001397187-26-000150"

def call(method, path="", body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(root + path, headers=headers, data=data, method=method)
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)

def snapshot(name, company, isin, exchange, symbol, code, currency, *, sec):
    security = call("POST", body={
        "company_name": company, "name": name, "isin": isin, "share_class": "Gewoon",
        "listings": [{"exchange": exchange, "symbol": symbol, "currency": currency, "quote_unit": "1",
                      "provider_identifiers": [{"provider": "eodhd", "code": code,
                                                "valid_from": "2020-01-01"}]}],
    })
    base = "/" + security["id"]
    print(name, security["id"], flush=True)
    for dataset in ("fundamentals", "eod"):
        status = call("POST", base + "/imports/eodhd/" + dataset)
        assert status["last_success"] and not status["last_failure"], (name, dataset, status)
    if sec:
        imported = call("POST", base + "/imports/sec")
        assert imported["message"] is None and (imported["status"] or {}).get("last_success"), imported
    made = call("POST", base + "/snapshots", {"reference_date": day})
    found = call("GET", base + "/snapshots/" + made["id"])
    print("SNAPSHOT", name, found["id"], "peildatum", day, flush=True)
    on_day = {v["concept"]: v for v in found["values"] if v["on_date"] == day and v["period"] is None}
    for concept in ("liquide_middelen", "bruto_schuld_totaal", "voorraden", "handelsvorderingen",
                    "schulden_aan_leveranciers", "aandelen_uitstaand", "netto_omzet",
                    "bedrijfsresultaat_ifrs"):
        value = on_day.get(concept)
        if value is None:
            reasons = [r for c in found["completeness"] if c["concept"] == concept
                       and c["on_date"] == day for r in c["reasons"]]
            print(name, concept, "ONTBREEKT", reasons, flush=True)
            continue
        source = value["sources"][0]
        print(name, concept, value["value"], source["source"], source["on_date"],
              source["source_path"], "| melding:", value.get("notice"), flush=True)
    return on_day

lulu = snapshot("Lululemon", "lululemon athletica inc.", "US5500211090", "XNAS", "LULU",
                "LULU.US", "USD", sec=True)
cash = lulu["liquide_middelen"]["sources"][0]
assert (cash["source"], cash["on_date"]) == ("sec", "2026-11-01"), cash
assert cash["source_path"].startswith("10-Q " + quarter), cash
debt = lulu["bruto_schuld_totaal"]
source = debt["sources"][0]
assert (source["source"], source["on_date"]) == ("sec", "2026-11-01"), debt
assert source["source_path"].startswith("10-Q " + quarter), debt
expected = Decimal("2177518000")
assert abs(Decimal(debt["value"]) - expected) <= expected * Decimal("0.005"), debt
shares = lulu["aandelen_uitstaand"]
assert Decimal(shares["value"]) == 104_013_000, shares
revenue = lulu["netto_omzet"]
expected = Decimal("10871400000")
assert abs(Decimal(revenue["value"]) - expected) <= expected * Decimal("0.005"), revenue
paths = [s["source_path"] for s in revenue["sources"]]
assert any(p.startswith("10-Q " + quarter) for p in paths), paths
print("OK Lululemon: opening 2026-11-01 uit 10-Q", quarter, "bruto schuld", debt["value"],
      "aandelen", shares["value"], "TTM-omzet", revenue["value"], flush=True)

asml = snapshot("ASML", "ASML Holding N.V.", "NL0010273215", "XAMS", "ASML", "ASML.AS", "EUR",
                sec=False)
cash = asml["liquide_middelen"]["sources"][0]
assert (cash["source"], cash["on_date"]) == ("eodhd", "2026-09-30"), cash
print("OK ASML: opening 2026-09-30 uit EODHD", flush=True)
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
begin "Lululemon en ASML importeren en snapshots op 2026-12-12 controleren"
must dc exec -T api python -c "$api_code"
lulu=$(sed -n 's/^Lululemon \([0-9a-f-]*\)$/\1/p' "$out")
[ -n "$lulu" ] || fail "Lululemon-ID ontbreekt"
if [ -n "$acceptatie" ]; then
    must dc up -d --wait web
    say "Lululemon: $origin/aandelen/$lulu#snapshots"
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD: Lululemon opent op 2026-11-01 uit het 10-Q, ASML blijft op 2026-09-30"
