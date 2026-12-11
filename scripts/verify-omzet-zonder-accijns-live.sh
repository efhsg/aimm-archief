#!/bin/sh
# Netto-omzet zonder accijns uit ESEF (bugfix valuta-als-woord-en-omzet-zonder-accijns):
# maakt Heineken en Diageo aan, importeert hun ESEF-filings (openbaar register, geen sleutel,
# geen modelbeurt) en toetst in Bevestiging netto-omzet, vindplaats, brutomarge en de
# brutomargecontrole, met tolerantie 0.
# Gebruik: sh scripts/verify-omzet-zonder-accijns-live.sh [--acceptatie]
set -u
acceptatie=
case $#:${1:-} in
    0:) ;;
    1:--acceptatie) acceptatie=1 ;;
    *) echo 'Gebruik: sh scripts/verify-omzet-zonder-accijns-live.sh [--acceptatie]' >&2; exit 2 ;;
esac
verify_name=verify-omzet-zonder-accijns-live
. "$(dirname "$0")/verify-live-lib.sh"

heineken='{"company_name":"Heineken N.V.","name":"Heineken","isin":"NL0000009165","share_class":"Gewoon","listings":[{"exchange":"XAMS","symbol":"HEIA","currency":"EUR","quote_unit":"1","provider_identifiers":[{"provider":"esef","code":"724500K5PTPSST86UQ23","valid_from":"2020-01-01"}]}]}'
diageo='{"company_name":"Diageo plc","name":"Diageo","isin":"GB0002374006","share_class":"Gewoon","listings":[{"exchange":"XLON","symbol":"DGE","currency":"GBP","quote_unit":"0.01","provider_identifiers":[{"provider":"esef","code":"213800ZVIELEA55JMJ32","valid_from":"2020-01-01"}]}]}'
api_code='
import json, os, sys, urllib.request
from decimal import Decimal

root = "http://127.0.0.1:8000/api/v1/securities"
headers = {"Authorization": "Bearer " + os.environ["AIMM_API_KEY"], "Content-Type": "application/json"}

def call(path="", body=None):
    request = urllib.request.Request(
        root + path, headers=headers, data=None if body is None else json.dumps(body).encode()
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)

if sys.argv[1] == "nieuw":
    print("EFFECT", call(body=json.loads(sys.argv[2]))["id"])
    sys.exit()

security, name, start, end, currency = sys.argv[1:6]
expected = json.loads(sys.argv[6])  # begrip -> [waarde, delen van de vindplaats]
rows = {
    row["concept"]: row
    for row in call("/" + security + "/confirmation")["rows"]
    if (row["period"] or {}).get("end") == end and row["concept"] in expected
}
for concept, (amount, parts) in expected.items():
    row = rows[concept]
    esef = [v for v in row["values"] if v["source"] == "esef"]
    assert esef, (concept, row)
    for value in esef:
        assert Decimal(value["value"]) == Decimal(amount) and value["currency"] == currency, value
        for part in parts:
            assert part in value["source_path"], (part, value)
    assert start == "-" or (row["usable"] and "filingtoets" not in (row["notice"] or "")), row
    print(f"OK {name} {concept} tot {end}: {amount} {currency}, vindplaats {esef[0]["source_path"]}", flush=True)
if start == "-":  # alleen omzet en vindplaats; de controle hoort bij Diageo
    sys.exit()
print(f"OK {name} omzet en brutomarge niet geblokkeerd", flush=True)
checks = [c for c in rows["netto_omzet"]["checks"] if c["start"] == start and c["end"] == end]
assert checks and all(c["outcome"] == "geslaagd" and c["currency"] == currency for c in checks), checks
print(f"OK {name} brutomargecontrole {start} t/m {end} geslaagd: {checks[0]["reason"]}", flush=True)
'

source_commit start

begin "Project, images, database en API"
live_project
must dc build db api
[ -z "$acceptatie" ] || must dc build web
must dc up -d --wait db
must dc run --rm -T migrate
must dc up -d --wait api

begin "Heineken aanmaken en ESEF-filings importeren"
must dc exec -T api python -c "$api_code" nieuw "$heineken"
heineken_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$heineken_id" ] || fail "geen effect-ID voor Heineken"
must dc run --rm -T api aimm import esef "$heineken_id"

begin "Diageo aanmaken en ESEF-filings importeren"
must dc exec -T api python -c "$api_code" nieuw "$diageo"
diageo_id=$(sed -n 's/^EFFECT \([0-9a-f-]\{36\}\)$/\1/p' "$out")
[ -n "$diageo_id" ] || fail "geen effect-ID voor Diageo"
must dc run --rm -T api aimm import esef "$diageo_id"

begin "Heineken: netto-omzet 2025 zonder accijns in Bevestiging"
must dc exec -T api python -c "$api_code" "$heineken_id" Heineken - 2025-12-31 EUR \
    '{"netto_omzet": ["28753000000", ["heia:RevenueLessExciseTaxExpense"]]}'

begin "Diageo: netto-omzet en brutomarge tot 30 juni 2026, controle geslaagd"
must dc exec -T api python -c "$api_code" "$diageo_id" Diageo 2025-07-01 2026-06-30 USD \
    '{"netto_omzet": ["19643000000", ["ifrs-full:Revenue", "deo:ExciseDuties", "deo:NetSales"]],
      "brutomarge": ["11681000000", ["ifrs-full:GrossProfit"]]}'

if [ -n "$acceptatie" ]; then
    must dc up -d --wait web
fi
source_commit end
say "VERIFICATIE GESLAAGD: netto-omzet zonder accijns bij Heineken en Diageo"
if [ -n "$acceptatie" ]; then
    say "Dossier: $origin/aandelen/$heineken_id#bevestiging"
    keep_project
fi
