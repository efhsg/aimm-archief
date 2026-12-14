#!/bin/sh
# Air Liquide met ESEF tot en met 2024, Nestlé met alleen EODHD.
# Gebruik: sh scripts/verify-boekjaren-uit-eodhd-live.sh [--acceptatie]
set -eu
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-boekjaren-uit-eodhd-live.sh [--acceptatie]' >&2; exit 2 ;;
esac
. "$(dirname "$0")/live-sleutel.sh"
live_key=${EODHD_API_KEY:-$(live_sleutel EODHD_API_KEY)}
if [ -z "$live_key" ]; then
    echo "EODHD_API_KEY ontbreekt in de omgeving." >&2
    exit 2
fi
verify_name=verify-boekjaren-uit-eodhd-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$live_key
export EODHD_API_KEY

air='{"company_name":"L'"'"'Air Liquide S.A.","name":"Air Liquide","isin":"FR0000120073","share_class":"Gewoon","listings":[{"exchange":"XPAR","symbol":"AI","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"eodhd","code":"AI.PA","valid_from":"2020-01-01"},{"provider":"esef","code":"969500MMPQVHK671GT54","valid_from":"2020-01-01"}]}]}'
nestle='{"company_name":"Nestlé S.A.","name":"Nestlé","isin":"CH0038863350","share_class":"Gewoon","listings":[{"exchange":"XSWX","symbol":"NESN","currency":"CHF","quote_unit":"1","provider_identifiers":[{"provider":"eodhd","code":"NESN.SW","valid_from":"2020-01-01"}]}]}'

api_code='
import json
import os
import sys
import urllib.request
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"], "Content-Type": "application/json"}

def call(path="", body=None):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(root + path, headers=headers, data=data)
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)

command, *args = sys.argv[1:]
if command == "nieuw":
    print("EFFECT", call(body=json.loads(args[0]))["id"])
    sys.exit()

security_id = args[0]
if command == "esef":
    from aimm.application import use_cases
    from aimm.application.bootstrap import Runtime
    from aimm.application.config import load_settings
    from aimm.evidence.adapters.esef import EsefSource

    class FilingsTot2024(EsefSource):
        def find_reports(self, identifier, period_from, period_until):
            return super().find_reports(identifier, period_from, min(period_until, date(2024, 12, 31)))

    runtime = Runtime(load_settings())
    try:
        outcomes = use_cases.import_reports(
            runtime.securities, runtime.evidence, runtime.import_lock, FilingsTot2024(),
            security_id=UUID(security_id), force=False, report_id=None,
            now=datetime(2026, 12, 1, tzinfo=UTC),
        )
        for outcome in outcomes:
            print(outcome.report.period_end, outcome.report.source_id, outcome.error or "opgeslagen")
        assert any(o.report.period_end == date(2024, 12, 31) and not o.failed for o in outcomes)
        assert all(not o.failed or o.report.error_count for o in outcomes)
    finally:
        runtime.dispose()
    sys.exit()

base = "/" + security_id
currency, amount, expected_sources = args[1:]
made = call(base + "/snapshots", {"reference_date": "2026-12-01"})
snapshot = call(base + "/snapshots/" + made["id"])
calculation = snapshot["calculation_currency"]
assert calculation, snapshot["id"]
assert (calculation["currency"], calculation["year"], calculation["source"]) == (currency, "2025", "EODHD"), calculation
(revenue,) = [
    row for row in snapshot["values"]
    if row["concept"] == "netto_omzet" and (row["period"] or {}).get("label") == "2025"
]
expected = Decimal(amount)
assert revenue["currency"] == currency, revenue
assert abs(Decimal(revenue["value"]) - expected) <= expected * Decimal("0.005"), revenue
assert any(s["source"] == "eodhd" and ".yearly.2025-12-31.totalRevenue" in s["source_path"] for s in revenue["sources"]), revenue
assert any(row["concept"] == "netto_omzet" and (row["period"] or {}).get("label") == "2025"
           and row["status"] == "beschikbaar" for row in snapshot["completeness"]), revenue
calendar = call(base + "/confirmation")["calendar"]
assert {p["source"].split(":")[0] for p in calendar} == set(expected_sources.split(",")), calendar
if "ESEF" in expected_sources:
    assert max(p["label"] for p in calendar if p["source"].startswith("ESEF:")) == "2024", calendar
else:
    assert sorted(p["label"] for p in calendar) == ["2021", "2022", "2023", "2024", "2025"], calendar
print(f"OK snapshot {snapshot["id"]}: {currency} · boekjaar 2025 · EODHD, netto-omzet {revenue["value"]}")
'
api() { must dc exec -T api python -c "$api_code" "$@"; }
effect_id() { sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out"; }

source_commit start
begin "Database en API van de proef"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "Air Liquide en Nestlé aanmaken en fundamentals importeren"
api nieuw "$air"
air_id=$(effect_id)
api nieuw "$nestle"
nestle_id=$(effect_id)
[ -n "$air_id" ] && [ -n "$nestle_id" ] || fail "effect-ID ontbreekt"
for id in "$air_id" "$nestle_id"; do
    must dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$id" --dataset fundamentals
done
api esef "$air_id"

begin "Snapshots op 1 december 2026 en bron van de boekjaren"
api snapshot "$air_id" EUR 26940200000 ESEF,EODHD
api snapshot "$nestle_id" CHF 89885000000 EODHD

if [ -n "$acceptatie" ]; then
    must dc up -d --wait web
    say "Nestlé: $origin/aandelen/$nestle_id#bevestiging"
    keep_project
fi
source_commit end
say "VERIFICATIE GESLAAGD: boekjaren uit EODHD bij Air Liquide en Nestlé"
