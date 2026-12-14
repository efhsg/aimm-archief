#!/bin/sh
# Air Liquide (halfjaarrapporteerder) uit EODHD-fundamentals en -splitsingen (twee data-requests).
# Gebruik: EODHD_API_KEY=… sh scripts/verify-aandelenstand-halfjaar-live.sh [--acceptatie]
set -u
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-aandelenstand-halfjaar-live.sh [--acceptatie]' >&2; exit 2 ;;
esac
. "$(dirname "$0")/live-sleutel.sh"
live_key=${EODHD_API_KEY:-$(live_sleutel EODHD_API_KEY)}
if [ -z "$live_key" ]; then
    echo "Geweigerd: EODHD_API_KEY ontbreekt in de omgeving; er is niets gestart." >&2
    exit 2
fi
verify_name=verify-aandelenstand-halfjaar-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$live_key
export EODHD_API_KEY

body='{"company_name":"L'"'"'Air Liquide S.A.","name":"Air Liquide","isin":"FR0000120073","share_class":"Gewoon","listings":[{"exchange":"XPAR","symbol":"AI","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"eodhd","code":"AI.PA","valid_from":"2020-01-01"}]}]}'
api_code='
import json, os, sys, urllib.request
from decimal import Decimal

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"], "Content-Type": "application/json"}
concept = "aandelen_uitstaand"

def call(path="", body=None):
    request = urllib.request.Request(
        root + path, headers=headers, data=None if body is None else json.dumps(body).encode()
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)

if sys.argv[1] == "nieuw":
    print("EFFECT", call(body=json.loads(sys.argv[2]))["id"])
    sys.exit()

base = "/" + sys.argv[1]

def snapshot(day):
    made = call(base + "/snapshots", {"reference_date": day})
    found = call(base + "/snapshots/" + made["id"])
    values = [v for v in found["values"] if v["concept"] == concept and v["on_date"] == day]
    rows = [r for r in found["completeness"] if r["concept"] == concept and r["on_date"] == day]
    print(f"Snapshot {found["id"]} op {day}: waarden {values}, controle {rows}", flush=True)
    return found["id"], values, rows

# 1 december 2025: de halfjaarstand van 30 juni 2025 (154 dagen oud) telt.
snapshot_id, values, _ = snapshot("2025-12-01")
(value,) = values
(source,) = value["sources"]
assert source["source"] == "eodhd" and source["on_date"] == "2025-06-30", source
assert Decimal(value["value"]) == Decimal("578077900"), value
print(f"OK Snapshot {snapshot_id}: 2025-12-01 {value["value"]} aandelen, kwartaaldatum 2025-06-30")

# 15 juni 2026: de stand van 31 december 2025 ligt vóór de splitsing van 8 juni 2026.
snapshot_id, values, rows = snapshot("2026-06-15")
assert not values, values
assert any("2026-06-08" in reason and "splitsing" in reason for r in rows for reason in r["reasons"]), rows
print(f"OK Snapshot {snapshot_id}: 2026-06-15 geen stand; de melding noemt de splitsing van 2026-06-08")
'

source_commit start

begin "Project, images, database en API"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "Air Liquide aanmaken en EODHD-fundamentals en -splitsingen importeren"
must dc exec -T api python -c "$api_code" nieuw "$body"
security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"
must dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset fundamentals
must dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset splits

begin "Aandelenstand op twee vaste peildatums"
must dc exec -T api python -c "$api_code" "$security_id"

if [ -n "$acceptatie" ]; then
    must dc up -d --wait web
fi
source_commit end
say "VERIFICATIE GESLAAGD: aandelenstand van Air Liquide op 1 december 2025 en 15 juni 2026"
if [ -n "$acceptatie" ]; then
    say "Dossier: $origin/aandelen/$security_id#snapshots"
    keep_project
fi
