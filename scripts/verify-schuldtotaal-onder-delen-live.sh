#!/bin/sh
# ASML uit ESEF-filing 23718 en EODHD-fundamentals (één betaalde data-request).
# Gebruik: EODHD_API_KEY=… sh scripts/verify-schuldtotaal-onder-delen-live.sh [--acceptatie]
set -u
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-schuldtotaal-onder-delen-live.sh [--acceptatie]' >&2; exit 2 ;;
esac
. "$(dirname "$0")/live-sleutel.sh"
live_key=${EODHD_API_KEY:-$(live_sleutel EODHD_API_KEY)}
if [ -z "$live_key" ]; then
    echo "Geweigerd: EODHD_API_KEY ontbreekt in de omgeving; er is niets gestart." >&2
    exit 2
fi
verify_name=verify-schuldtotaal-onder-delen-live
. "$(dirname "$0")/verify-live-lib.sh"
EODHD_API_KEY=$live_key
export EODHD_API_KEY

body='{"company_name":"ASML Holding N.V.","name":"ASML","isin":"NL0010273215","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"ASML","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"724500Y6DUVHQD6OXN27","valid_from":"2020-01-01"},{"provider":"eodhd","code":"ASML.AS","valid_from":"2020-01-01"}]}]}'
api_code='
import json, os, sys, urllib.request
from decimal import Decimal

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"], "Content-Type": "application/json"}
concept = "bruto_schuld_totaal"

def call(path="", body=None):
    request = urllib.request.Request(
        root + path, headers=headers, data=None if body is None else json.dumps(body).encode()
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)

def near(actual, expected):
    return abs(actual - expected) <= abs(expected) * Decimal("0.005")

if sys.argv[1] == "nieuw":
    print("EFFECT", call(body=json.loads(sys.argv[2]))["id"])
    sys.exit()

security, imported = sys.argv[1:]
base = "/" + security
totals = [Decimal(value) for value in imported.split("|")]
rows = {r["on_date"]: r for r in call(base + "/confirmation")["rows"] if r["concept"] == concept}
for year, expected, original in zip((2024, 2025), (Decimal("4687600000"), Decimal("4390900000")), totals, strict=True):
    end = f"{year}-12-31"
    row = rows[end]
    print(f"Bevestiging {end}: geboekt EODHD-totaal {original} EUR, status {row["status"]}, melding {row["notice"]}", flush=True)
    derived = year == 2025 and not near(original, expected)
    if derived:
        assert row["status"] == "afgeleid" and row["derived_currency"] == "EUR", row
        amount = Decimal(row["derived_value"])
        for part in ("filing 23718", "LongtermBorrowings", "CurrentPortionOfLongtermBorrowings",
                     "longTermDebt", "shortLongTermDebt", f"EODHD-totaal {original} EUR"):
            assert part in (row["notice"] or ""), row
    else:
        assert row["status"] == "leidend" and "telt zonder document" in (row["notice"] or ""), row
        (source,) = row["values"]
        assert source["source"] == "eodhd" and source["currency"] == "EUR", source
        amount = Decimal(source["value"])
        assert amount == original, (amount, original)
    assert row["period_label"] == str(year) and row["usable"] and near(amount, expected), row
    print(f"OK Bevestiging {end}: {amount} EUR telt", flush=True)

snapshot = call(base + "/snapshots", {"reference_date": "2026-03-31"})
snapshot = call(base + "/snapshots/" + snapshot["id"])
(value,) = [v for v in snapshot["values"] if v["concept"] == concept and v["on_date"] == "2025-12-31"]
(result,) = [r for r in snapshot["completeness"] if r["concept"] == concept and r["on_date"] == "2025-12-31"]
assert value["currency"] == "EUR" and near(Decimal(value["value"]), Decimal("4390900000")), value
assert result["status"] == "beschikbaar" and Decimal(result["value"]) == Decimal(value["value"]), result
assert Decimal(value["value"]) == amount, value
if derived:
    assert value["origin"] == "afgeleid", value
    assert {(s["source"], s["origin"], s["source_path"]) for s in value["sources"]} == {
        ("esef", "23718", "ifrs-full:LongtermBorrowings"),
        ("esef", "23718", "ifrs-full:CurrentPortionOfLongtermBorrowings"),
    }, value
else:
    assert value["origin"] == "bevestigd" and all(s["source"] == "eodhd" for s in value["sources"]), value
print(f"OK Snapshot {snapshot["id"]}: 2025-12-31 {value["value"]} EUR beschikbaar")
'

source_commit start

begin "Project, images, database en API"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "ASML aanmaken en ESEF-filing 23718 en EODHD-fundamentals importeren"
must dc exec -T api python -c "$api_code" nieuw "$body"
security_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$security_id" ] || fail "geen effect-ID"
must dc run --rm -T api aimm import esef "$security_id" --filing 23718
must dc run --rm -T -e EODHD_API_KEY api aimm import eodhd "$security_id" --dataset fundamentals

begin "Oorspronkelijke EODHD-totalen voor 2024 en 2025 uit de opgeslagen levering lezen"
must dc exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"' sh "
    SELECT payload #>> '{Financials,Balance_Sheet,yearly,2024-12-31,shortLongTermDebtTotal}',
           payload #>> '{Financials,Balance_Sheet,yearly,2025-12-31,shortLongTermDebtTotal}'
    FROM evidence.deliveries
    WHERE provider = 'eodhd' AND provider_code = 'ASML.AS' AND dataset = 'fundamentals'
    ORDER BY fetched_at DESC LIMIT 1"
totals=$(cat "$out")

begin "Bruto schuld totaal in Bevestiging en in een nieuw snapshot"
must dc exec -T api python -c "$api_code" "$security_id" "$totals"

if [ -n "$acceptatie" ]; then
    must dc up -d --wait web
fi
source_commit end
say "VERIFICATIE GESLAAGD: bruto schuld totaal van ASML in Bevestiging en snapshot"
if [ -n "$acceptatie" ]; then
    say "Dossier: $origin/aandelen/$security_id#bevestiging"
    keep_project
fi
