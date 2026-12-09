#!/bin/sh
# Controleer de getelde IFRS-waarden in Bevestiging met filings 23718 en 23719, waaronder de
# kortlopende contractverplichtingen van ASML.
# Gebruik: sh scripts/verify-een-stelsel-uit-esef-live.sh [--acceptatie]
set -u
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-een-stelsel-uit-esef-live.sh [--acceptatie]' >&2; exit 2 ;;
esac
verify_name=verify-een-stelsel-uit-esef-live
. "$(dirname "$0")/verify-live-lib.sh"

asml='{"company_name":"ASML Holding N.V.","name":"ASML","isin":"NL0010273215","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"ASML","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"724500Y6DUVHQD6OXN27","valid_from":"2026-01-01"}]}]}'
ahold='{"company_name":"Koninklijke Ahold Delhaize N.V.","name":"Ahold Delhaize","isin":"NL0011794037","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"AD","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"724500C9GNBV20UYRX36","valid_from":"2026-01-01"}]}]}'
api_code='
import json
import os
import sys
import urllib.request
from decimal import Decimal

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"], "Content-Type": "application/json"}

def call(path="", body=None):
    request = urllib.request.Request(
        root + path, headers=headers, data=None if body is None else body.encode()
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)

if sys.argv[1] == "nieuw":
    print("EFFECT", call(body=sys.argv[2])["id"])
    sys.exit()

security, name, filing = sys.argv[1:]
# Bedragen in EUR uit de xBRL-JSON van de genoemde filing op filings.xbrl.org.
expected = {"2024": (3205600000, 8349000000), "2025": (2710400000, 10213000000)}
if name == "Ahold":
    expected = {"2025": (2564000000, 2264000000)}
rows = {(r["period_label"], r["concept"]): r for r in call(f"/{security}/confirmation")["rows"]}
concepts = ("capex_totaal", "nettowinst_gewone_aandeelhouders")
for year, values in expected.items():
    for concept, amount in zip(concepts, values, strict=True):
        row = rows.get((year, concept))
        assert row and row["usable"] and row["automatic"] and row["values"], (name, year, concept, row)
        value = row["values"][0]
        assert (value["source"], value["origin"], value["currency"], Decimal(value["value"])) == (
            "esef", filing, "EUR", amount
        ), (name, year, concept, amount, value)
        print(f"OK {name} {year} {concept}: {amount} EUR telt uit {value["source_path"]}", flush=True)

if name == "ASML":
    # Kortlopende contractverplichtingen 2025: EUR 16.006,3 mln uit filing 23718, tolerantie 0,5%.
    row = rows.get(("2025", "contractverplichtingen"))
    assert row and row["usable"] and row["automatic"] and row["values"], row
    value = row["values"][0]
    assert (value["source"], value["origin"], value["currency"]) == ("esef", filing, "EUR"), value
    assert abs(Decimal(value["value"]) / Decimal(16006300000) - 1) <= Decimal("0.005"), value
    print(f"OK ASML 2025 contractverplichtingen: {value["value"]} EUR telt uit {value["source_path"]}", flush=True)

if name == "Ahold":
    row = rows.get(("2025", "afschrijvingen_amortisatie"))
    assert row is None or all(v["source"] != "esef" for v in row["values"]), row
    print("OK Ahold 2025 afschrijvingen_amortisatie: geen ESEF-waarde", flush=True)
'

source_commit start
begin "Database en API van de proef"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "ASML aanmaken en ESEF-filing 23718 controleren"
must dc exec -T api python -c "$api_code" nieuw "$asml"
asml_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$asml_id" ] || fail "geen effect-ID voor ASML"
must dc run --rm -T api aimm import esef "$asml_id" --filing 23718
must dc exec -T api python -c "$api_code" "$asml_id" ASML 23718

begin "Ahold aanmaken en ESEF-filing 23719 controleren"
must dc exec -T api python -c "$api_code" nieuw "$ahold"
ahold_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$ahold_id" ] || fail "geen effect-ID voor Ahold"
must dc run --rm -T api aimm import esef "$ahold_id" --filing 23719
must dc exec -T api python -c "$api_code" "$ahold_id" Ahold 23719

if [ -n "$acceptatie" ]; then
    must dc up -d --wait web
fi
source_commit end
say "VERIFICATIE GESLAAGD: getelde ESEF-waarden voor ASML en Ahold"
if [ -n "$acceptatie" ]; then
    say "ASML → Bevestiging: $origin/aandelen/$asml_id#bevestiging"
    keep_project
fi
